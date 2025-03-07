import json
import logging
import os
import sys
from pathlib import Path

import boto3
import streamlit as st

path = Path(os.path.dirname(__file__))
sys.path.append(str(path.parent.parent.absolute()))
sys.path.append(str(path.parent.absolute()))

from components.constants import (
    MAX_CHARS_DESCRIPTION,
    MAX_CHARS_FEW_SHOTS_INPUT,
    MAX_CHARS_FEW_SHOTS_OUTPUT,
    MAX_FEW_SHOTS,
)
from components.frontend import show_cover
from components.generation_util import clear_results, init_session_vars
from components.model_spec_utils import get_models_specs  # noqa: E402
from components.session_utils import run_genai_query
from components.styling import set_page_styling  # noqa: E402
from st_pages import hide_pages

LOGGER = logging.Logger("CodeConverter-Tab", level=logging.DEBUG)
HANDLER = logging.StreamHandler(sys.stdout)
HANDLER.setFormatter(logging.Formatter("%(levelname)s | %(name)s | %(message)s"))
LOGGER.addHandler(HANDLER)
BUCKET_NAME = "booking-data-12456"
S3 = boto3.resource("s3")

COVER_IMAGE = os.environ.get("COVER_IMAGE_URL")
ASSISTANT_AVATAR = os.environ.get("ASSISTANT_AVATAR_URL")
TITLE = ""
DESCRIPTION = ""
PAGE_TITLE = "Code Converter"
PAGE_ICON = ":computer:"


# page config
st.set_page_config(
    page_title=PAGE_TITLE,
    page_icon=PAGE_ICON,
    layout="centered",
    initial_sidebar_state="expanded",
)  # page width, form borders, message styling
style_placeholder = st.empty()
with style_placeholder:
    set_page_styling()

# display cover immediately so that it does not pop in and out on every page refresh
cover_placeholder = st.empty()
with cover_placeholder:
    show_cover(
        title=TITLE,
        description=DESCRIPTION,
        image_url=COVER_IMAGE,
        max_width="100%",
    )

# custom page names in the sidebar
hide_pages(["Home"])

#########################
#       CONSTANTS
#########################

# page name for caching
PAGE_NAME = "code-conversion"

# LLM models
MODELS_DISPLAYED, MODEL_SPECS = get_models_specs(sm_endpoints={}, path=path)


def update_code():
    if code:
        st.session_state["input_code"] = code


def update_template():
    if template:
        st.session_state["input_template"] = template


def show_few_shots_fields(idx: int) -> None:
    """
    Show input fields for few shots
    """

    col1, col2 = st.columns([0.5, 0.5])
    _exemplar_output = """{
    "Attribute_1": "The correct value of Attribute_1",
    "Attribute_2": "The correct value of Attribute_2",
}"""

    with col1:
        few_shots_input = st.text_area(
            placeholder="Exemplar Input",
            label="Input:",
            label_visibility="collapsed" if idx != 0 else "visible",
            key=f"few_shots_input_{idx}",
            height=120,
            max_chars=MAX_CHARS_FEW_SHOTS_INPUT,
        )
    with col2:
        few_shots_output = st.text_area(
            placeholder=_exemplar_output,
            label="Output:",
            label_visibility="collapsed" if idx != 0 else "visible",
            key=f"few_shots_output_{idx}",
            height=120,
            max_chars=MAX_CHARS_FEW_SHOTS_OUTPUT,
        )

    return {
        "input": few_shots_input,
        "output": few_shots_output,
    }


def fill_few_shots_fields(idx: int) -> None:
    """
    Fill input fields for few shots
    """
    col1, col2 = st.columns([0.5, 0.5])

    with col1:
        few_shots_input = st.text_area(
            label="Input:",
            label_visibility="collapsed" if idx != 0 else "visible",
            key=f"few_shots_input_{idx}",
            height=120,
            max_chars=MAX_CHARS_FEW_SHOTS_INPUT,
            value=json.dumps(st.session_state["few_shots"][idx]["input"], indent=4),
        )
    with col2:
        few_shots_output = st.text_area(
            label="Output:",
            label_visibility="collapsed" if idx != 0 else "visible",
            key=f"few_shots_output_{idx}",
            height=120,
            max_chars=MAX_CHARS_FEW_SHOTS_OUTPUT,
            value=json.dumps(st.session_state["few_shots"][idx]["output"], indent=4),
        )

    return {
        "input": few_shots_input,
        "output": few_shots_output,
    }


#########################
# SESSION STATE VARIABLES
#########################

# reset_session_state(page_name=PAGE_NAME)

st.session_state.setdefault("ai_model", MODELS_DISPLAYED[MODELS_DISPLAYED.index("Bedrock: Claude 3.5 Sonnet")])

LOGGER.log(logging.DEBUG, (f"ai_model selected: {st.session_state['ai_model']}"))

init_session_vars()


#########################
#        SIDEBAR
#########################

list_of_workflows = []
bucket = S3.Bucket(BUCKET_NAME)
for obj in bucket.objects.filter(Prefix="workflows/"):
    if obj.key.endswith("/") and obj.key != "workflows/":
        list_of_workflows.append(str(obj.key).split("/")[-2])

# sidebar
with st.sidebar:
    st.subheader("Parameters")

    # answer generation
    ai_model = st.selectbox(
        label="Language model:",
        options=MODELS_DISPLAYED,
        key="ai_model",
        help="The app provides flexibility to choose a large language model.",
    )
    temperature = st.slider(
        label="Temperature:",
        value=MODEL_SPECS[st.session_state["ai_model"]]["TEMPERATURE_DEFAULT"],
        min_value=0.0,
        max_value=1.0,
        key="temperature",
    )

    with st.expander("Read more"):
        st.markdown("""to add""")


#########################
#      MAIN APP PAGE
#########################

tabs = [
    ":scroll: **1. Convert File**",
    ":heavy_plus_sign: **2. Instructions (optional)**",
    ":books: **3. Examples (optional)**",
    ":page_facing_up: **4. Template (optional)**",
]

tab_code, tab_instructions, tab_few_shots, tab_template = st.tabs(tabs)


with tab_code:
    st.radio(
        label="Please provide the code to be translated.",  # noqa: E501
        label_visibility="visible",
        key="code_input_type",
        options=["Upload code", "Enter code manually"],
        index=1,
        on_change=clear_results,
    )
    if st.session_state["code_input_type"] == "Upload code":
        st.markdown(
            "Note: the code or workflow must be syntactically correct in the input file"  # noqa: E501
        )
        code = st.file_uploader(
            label="Upload your code input:",
            accept_multiple_files=False,
            key=f"code_{st.session_state['code_uploader_key']}",
        )

    with st.expander(":computer: Paste your file here", expanded=True):
        code = st.text_area(
            "code",
            key="entered_code",
            height=500,
            label_visibility="collapsed",
            on_change=update_code,
            value=st.session_state["input_code"],
        )

    input_language = None

    col_1, col_2 = st.columns([0.50, 0.50])
    with col_1:
        input_language = st.text_input(
            label="Input language/ file type:",
            placeholder="e.g. Java",
            value=input_language,
            key="input_language",
            # on_change=clear_results,
        )

    with col_2:
        output_language = st.text_input(
            label="Output language/ file type:",
            placeholder="e.g. Python",
            value=None,
            key="output_language",
            # on_change=clear_results,
        )

    if code:
        st.session_state["input_code"] = code

        if st.button(":writing_hand: Generate Code"):
            with st.spinner("Translating..."):
                # run_generation()
                run_genai_query(MODEL_SPECS, ASSISTANT_AVATAR, action="generate_code")
            LOGGER.info(f"Session code: {st.session_state['input_code']}")

            # here goes the proposed email response
            with st.expander(":pencil: Code response by the LLM.", expanded=True):
                if "llm_code_response" not in st.session_state or st.session_state["llm_code_response"] is None:
                    st.markdown("Please generate code to populate this section.")
                    st.markdown("")
                else:
                    LOGGER.info(f"llm code: {st.session_state['llm_code_response']}")
                    # st.write(st.session_state["llm_code_response"])
                    st.code(st.session_state["llm_code_response"], language=st.session_state["output_language"])

with tab_instructions:
    instructions = st.text_area(
        placeholder="Please enter the instructions",
        label="You can provide optional code-level instructions such as formatting descriptions and code definitions.",  # noqa: E501
        label_visibility="visible",
        key="instructions",
        height=150,
        max_chars=MAX_CHARS_DESCRIPTION,
    )

with tab_few_shots:
    st.radio(
        label="Please provide few-shot examples",  # noqa: E501
        label_visibility="visible",
        key="few_shots_input_type",
        options=["Upload few shots", "Enter few shots manually"],
        index=1,
    )
    if st.session_state["few_shots_input_type"] == "Upload few shots":
        st.markdown(
            (
                "Note: examples must be formatted as JSON list and contain two fields: **input** and **output**."  # noqa: E501
                "\n\n**output** must be a dictionary with the same key as the attributes you want to extract."  # noqa: E501
            )
        )
        few_shots = st.file_uploader(
            label="Upload your examples:",
            accept_multiple_files=False,
            key=f"few_shots_{st.session_state['few_shots_uploader_key']}",
            type=["json"],
        )
        few_shots_placeholder = st.empty()
        if few_shots is not None:
            with few_shots_placeholder.container():
                st.session_state["few_shots"] = json.load(few_shots)
                st.session_state["num_few_shots"] = len(st.session_state["few_shots"])
                for idx in range(st.session_state["num_few_shots"]):
                    entity_dict = fill_few_shots_fields(idx)
    else:
        few_shots_placeholder = st.empty()
        col_add, col_remove, _ = st.columns([0.11, 0.12, 0.70])
        with col_add:
            if st.button(
                ":heavy_plus_sign: Add",
                key="add_few_shots",
                disabled=st.session_state["num_few_shots"] == MAX_FEW_SHOTS,
                use_container_width=True,
            ):
                st.session_state["num_few_shots"] += 1
        with col_remove:
            if st.button(
                ":heavy_minus_sign: Remove",
                key="remove_few_shots",
                disabled=st.session_state["num_few_shots"] == 0,
                use_container_width=True,
            ):
                st.session_state["num_few_shots"] = max(0, st.session_state["num_few_shots"] - 1)

        with few_shots_placeholder.container():
            st.session_state["few_shots"] = []
            for idx in range(st.session_state["num_few_shots"]):
                entity_dict = show_few_shots_fields(idx)
                if entity_dict["input"].strip() and entity_dict["output"].strip():
                    st.session_state["few_shots"].append(entity_dict)

with tab_template:
    st.radio(
        label="Please provide file template to be filled.",  # noqa: E501
        label_visibility="visible",
        key="template_input_type",
        options=["Upload template", "Enter template manually"],
        index=1,
        on_change=clear_results,
    )
    if st.session_state["template_input_type"] == "Upload template":
        st.markdown(
            "Note: the template should either have empty or constant fields"  # noqa: E501
        )
        template = st.file_uploader(
            label="Upload your template:",
            accept_multiple_files=False,
            key=f"template_{st.session_state['template_uploader_key']}",
        )

    with st.expander(":computer: Paste your template here", expanded=True):
        template = st.text_area(
            "template",
            key="entered_template",
            height=500,
            label_visibility="collapsed",
            on_change=update_template,
            value=st.session_state["input_template"],
        )
