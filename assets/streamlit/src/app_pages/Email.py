"""
Copyright 2023 Amazon.com, Inc. or its affiliates. All Rights Reserved.

This is AWS Content subject to the terms of the Customer Agreement
----------------------------------------------------------------------
File content:
    Streamlit app: Email generation
"""

#########################
#    IMPORTS & LOGGER
#########################

import io
import logging
import os
import sys
from pathlib import Path

import boto3
import docx
import docx2txt
import streamlit as st
from PIL import Image, ImageOps
from st_pages import hide_pages
from streamlit_extras.switch_page_button import switch_page

path = Path(os.path.dirname(__file__))
sys.path.append(str(path.parent.parent.absolute()))

import components.authenticate as authenticate  # noqa: E402
from components.frontend import show_cover, show_footer  # noqa: E402
from components.model_spec_utils import get_models_specs  # noqa: E402
from components.session_utils import run_genai_query  # noqa: E402
from components.styling import set_page_styling  # noqa: E402

LOGGER = logging.Logger("Email-Tab", level=logging.DEBUG)
HANDLER = logging.StreamHandler(sys.stdout)
HANDLER.setFormatter(logging.Formatter("%(levelname)s | %(name)s | %(message)s"))
LOGGER.addHandler(HANDLER)
BUCKET_NAME = os.environ["BUCKET_NAME"]
S3 = boto3.resource("s3")

#########################
#     COVER & CONFIG
#########################

# titles
COVER_IMAGE = os.environ.get("COVER_IMAGE_URL")
ASSISTANT_AVATAR = os.environ.get("ASSISTANT_AVATAR_URL")

TITLE = ""
DESCRIPTION = ""
PAGE_TITLE = "Centrica Emails"
PAGE_ICON = ":email:"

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
#  CHECK LOGIN (do not delete)
#########################

# switch to home page if not authenticated
authenticate.set_st_state_vars()
# st.session_state["authenticated"] = True
if not st.session_state["authenticated"]:
    switch_page("Home")

#########################
#       CONSTANTS
#########################

# page name for caching
PAGE_NAME = "email-creation"

# LLM models
MODELS_DISPLAYED, MODEL_SPECS = get_models_specs(sm_endpoints={}, path=path)

#########################
# SESSION STATE VARIABLES
#########################

# reset_session_state(page_name=PAGE_NAME)

st.session_state.setdefault("ai_model", MODELS_DISPLAYED[MODELS_DISPLAYED.index("Bedrock: Claude 3 Sonnet")])

LOGGER.log(logging.DEBUG, (f"ai_model selected: {st.session_state['ai_model']}"))

st.session_state.setdefault("llm_email", None)
st.session_state.setdefault("email", None)
st.session_state.setdefault("meter_images", None)


def reset_meter_reads():
    st.session_state["meter_images"] = None
    st.session_state["llm_email"] = None


#########################
#        SIDEBAR
#########################

list_of_emails = []
bucket = S3.Bucket(BUCKET_NAME)
for obj in bucket.objects.filter(Prefix="Example Emails/"):
    if not obj.key.endswith("/"):
        list_of_emails.append(str(obj.key).split("/")[-1].rsplit(".", 1)[0])
# sidebar
with st.sidebar:
    st.subheader("Email Inbox")

    # user file uploader
    chosen_email = st.selectbox(
        label="Choose an Email from the list:",
        options=list_of_emails,
        on_change=reset_meter_reads,
        key="chosen_email",
    )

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
    doc_length = st.slider(
        label="Max email length:",
        value=4000,
        min_value=100,
        max_value=8191,
        key="output_length",
    )

    with st.expander("Read more"):
        st.markdown(
            """
- **Email**: The required email type to generate emails for.
- **Language model**: which foundation model is used to generate the answer. Various models may have different accuracy and answer latency.
- **Temperature**: temperature controls model creativity. Higher values results in more creative answers, while lower values make them more deterministic.
- **Max email length**: maximum number of characters in the generated email. Longer outputs may require more time to be generated.
"""  # noqa: E501
        )

#########################
#      MAIN APP PAGE
#########################

customer_email_text = ""


def update_email():
    if customer_email_text:
        st.session_state["email"] = customer_email_text


with st.expander(":bulb: You are interacting with Generative AI enabled system. Expand to show instructions."):
    st.markdown(
        """- This page allows you to generate response emails.
- In the section below, you can edit a suggested email response generated by an LLM.
- You can also find the received email thread from the customer below that.
"""
    )

# UI tabs
tab_email, tab_meter_images = st.tabs(
    [
        ":email: Email Draft",
        ":frame_with_picture: Meter Images",
    ]
)
if chosen_email is not None:
    # translating customer email to text
    body = bucket.Object(f"Example Emails/{chosen_email}.docx").get()["Body"].read()
    file_doc = io.BytesIO(body)
    document = docx.Document(docx=file_doc)
    with tab_email:
        full_text = ""
        for p in document.paragraphs:
            full_text += p.text
        # here goes the received customer email
        st.session_state["email"] = full_text
        with st.expander(":email: Customer email thread.", expanded=True):
            customer_email_text = st.text_area(
                "customer_email",
                key="customer_email",
                height=500,
                label_visibility="collapsed",
                on_change=update_email(),
                value=st.session_state["email"],
            )

        st.session_state["email"] = customer_email_text

        # submit button
        if st.button(":writing_hand: Generate email"):
            run_genai_query(MODEL_SPECS, ASSISTANT_AVATAR, action="generate_email")
        LOGGER.info(f"Email: {customer_email_text}")
        LOGGER.info(f"Session Email: {st.session_state['email']}")

        # here goes the proposed email response
        with st.expander(":pencil: Customize the generated email response by the LLM.", expanded=True):
            if "llm_email" not in st.session_state or st.session_state["llm_email"] is None:
                st.markdown("Please generate an email to populate this section.")
                st.markdown("")
            else:
                LOGGER.info(f"llm email reply: {st.session_state['llm_email']}")
                st.write(st.session_state["llm_email"])
    with tab_meter_images:
        has_pic_tags = any("pic:pic" in run.element.xml for paragraph in document.paragraphs for run in paragraph.runs)

        if not has_pic_tags:
            st.write("No meter images found in the document.")
        else:
            st.subheader("Meter Images")
            st.write("Review the following meter images and their suggested meter reads:")
            local_filename = f"meter_images/{chosen_email}.docx"
            img_file_path = f"meter_images/{chosen_email}/"
            os.makedirs(img_file_path, exist_ok=True)
            if not os.path.isfile(local_filename):
                bucket.download_file(f"Example Emails/{chosen_email}.docx", local_filename)
            if "meter_images" not in st.session_state or st.session_state["meter_images"] is None:
                run_genai_query(MODEL_SPECS, ASSISTANT_AVATAR, action="read_meters")

            docx2txt.process(local_filename, img_file_path)

            img = []
            filenames = []
            for img_file in os.listdir(img_file_path):
                img.append(img_file_path + img_file)
                filenames.append(img_file)

            if img:
                for filename, image in zip(filenames, img):
                    col1, col2 = st.columns([0.60, 0.40])

                    try:
                        value = st.session_state["meter_images"][filename]
                    except Exception:
                        value = ""

                    with col1:
                        image = Image.open(image)
                        image = ImageOps.exif_transpose(image)
                        st.image(image, caption=filename, use_column_width=True)
                    with col2:
                        read = st.text_area(
                            label="Suggested Read:",
                            key=f"human_meter_read_{filename}",
                            height=25,
                            value=value,
                        )

# footnote
show_footer()
