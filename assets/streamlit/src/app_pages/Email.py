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

import logging
import os
import sys
from pathlib import Path

import pandas as pd
import streamlit as st
from st_pages import hide_pages
from streamlit_extras.switch_page_button import switch_page

path = Path(os.path.dirname(__file__))
sys.path.append(str(path.parent.parent.absolute()))

import components.authenticate as authenticate  # noqa: E402
from components.constants import (
    DATE_TOOLTIP,
    SORT_TOOLTIP,
    TS_USER_PROMPT,
    UPLOADER_TOOLTIP,
    USER_CODE_TOOLTIP,
)
from components.data_loader_utils import process_user_data
from components.frontend import show_cover, show_footer  # noqa: E402
from components.model_spec_utils import get_models_specs  # noqa: E402
from components.plot_utils import plot_line
from components.session_utils import (  # noqa: E402
    clear_results,
    run_download_query,
    run_genai_query,
)
from components.stats_utils import add_row, generate_row
from components.styling import set_page_styling  # noqa: E402

LOGGER = logging.Logger("Email-Tab", level=logging.DEBUG)
HANDLER = logging.StreamHandler(sys.stdout)
HANDLER.setFormatter(logging.Formatter("%(levelname)s | %(name)s | %(message)s"))
LOGGER.addHandler(HANDLER)

#########################
#     COVER & CONFIG
#########################

# titles
COVER_IMAGE = os.environ.get("COVER_IMAGE_URL")
ASSISTANT_AVATAR = os.environ.get("ASSISTANT_AVATAR_URL")
TITLE = "Bedrock TimeStory"
DESCRIPTION = "Time Series Analysis by LLM"
PAGE_TITLE = "Bedrock TimeStory"
PAGE_ICON = ":chart_with_upwards_trend:"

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

st.session_state.setdefault(
    "ai_model", MODELS_DISPLAYED[MODELS_DISPLAYED.index("Bedrock: Claude Instant")]
)

LOGGER.log(logging.DEBUG, (f"ai_model selected: {st.session_state['ai_model']}"))

st.session_state.setdefault("llm_email", None)
st.session_state.setdefault("user_processed_data", None)
st.session_state.setdefault("user_timeseries_length", None)
st.session_state.setdefault("user_timeseries_indices", [])
st.session_state.setdefault("email_params", None)
st.session_state.setdefault("ts_json", None)
st.session_state.setdefault("key_stats_vectors", None)
st.session_state.setdefault("ts_summary", None)
st.session_state.setdefault("generation_stats", None)
st.session_state.setdefault("rows", [])
st.session_state.setdefault("stat_functions", {})

#########################
#        SIDEBAR
#########################

# sidebar
with st.sidebar:
    st.subheader("Input Time Series and Period")

    # user file uploader
    uploaded_file = st.file_uploader(
        label="Choose a CSV file:",
        type="csv",
        key="user_raw_data",
        help=UPLOADER_TOOLTIP,
    )

    if uploaded_file is not None:
        sorted_flag = st.toggle(
            "Uploaded data is sorted", value=True, key="sorted", help=SORT_TOOLTIP
        )
        dated_flag = st.toggle(
            "Uploaded data has a temporal column (1st column)",
            value=True,
            key="dated",
            help=DATE_TOOLTIP,
        )
        (
            processed_dataframe,
            user_timeseries_length,
            raw_length,
            user_temporal_indices,
        ) = process_user_data(uploaded_file, sorted_flag, dated_flag)
        st.write(
            f"Uploaded {raw_length} rows. Processed {user_timeseries_length} valid rows."
        )
        st.session_state["user_processed_data"] = processed_dataframe
        st.session_state["user_timeseries_length"] = user_timeseries_length
        st.session_state["user_timeseries_indices"] = user_temporal_indices

    if (
        st.session_state["user_processed_data"] is not None
        and len(st.session_state["user_timeseries_indices"]) > 0
    ):
        max_length = st.session_state["user_timeseries_length"]
        first_date, last_date = st.select_slider(
            "Select the data range to analyse:",
            options=st.session_state["user_timeseries_indices"],
            value=(
                st.session_state["user_timeseries_indices"][max_length - 31],
                st.session_state["user_timeseries_indices"][max_length - 1],
            ),
        )
        t_col = st.session_state["user_processed_data"].columns.values[0]
        st.session_state["first_index"] = (
            st.session_state["user_processed_data"]
            .index[st.session_state["user_processed_data"][t_col] == first_date]
            .values[0]
        )
        st.session_state["last_index"] = (
            st.session_state["user_processed_data"]
            .index[st.session_state["user_processed_data"][t_col] == last_date]
            .values[0]
        )

    # answer generation
    st.subheader("Model & Opinion Level")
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
        value=1000,
        min_value=100,
        max_value=8191,
        key="output_length",
    )

    with st.expander("Read more"):
        st.markdown(
            """
- **Language model**: which foundation model is used to generate the answer. Various models may have different accuracy and answer latency.
- **Temperature**: temperature controls model creativity. Higher values results in more creative answers, while lower values make them more deterministic.
- **Max email length**: maximum number of characters in the generated email. Longer outputs may require more time to be generated.
"""  # noqa: E501
        )

#########################
#      MAIN APP PAGE
#########################

# info
with st.expander(
    ":bulb: You are interacting with Generative AI enabled system. Expand to show instructions."
):
    st.markdown(
        """- This page allows you to generate response emails 
"""
    )

with st.expander(
    ":pencil: Customize the generation prompt used as input to the LLM.", expanded=True
):
    st.markdown(
        "Select the key statistical functions to be computed on the time series. These will be added to the {key_stats} section in your prompt below."
    )
    col1, col2, col3 = st.columns([1, 2, 3])
    with col1:
        st.markdown("**Name**")
    with col2:
        st.markdown("**Code**", help=USER_CODE_TOOLTIP)
    with col3:
        st.markdown("**Prompt**")

    for row in st.session_state["rows"]:
        row_data = generate_row(row)
        st.session_state["stat_functions"][row] = row_data
    st.button("add function", on_click=add_row)

    if len(st.session_state["stat_functions"]) > 0:
        replacement = ""
        for _, st_func in st.session_state["stat_functions"].items():
            if len(st_func["prompt"]) > 0:
                replacement += f" - {st_func['prompt'][0]} \n"
            elif len(st_func["name"]) > 0:
                replacement += f" - {st_func['name'][0]} \n"
        TS_USER_PROMPT = (
            TS_USER_PROMPT.split("<stats>")[0]
            + "<stats>\n"
            + replacement
            + "{key_stats}\n</stats>"
        )
    st.text_area(
        "prompt",
        key="prompt",
        height=1070,
        label_visibility="collapsed",
        value=TS_USER_PROMPT,
    )


# submit button
if st.button(":writing_hand: Generate email"):
    run_genai_query(MODEL_SPECS, ASSISTANT_AVATAR)

if st.session_state["ts_summary"] is not None:
    # time series analysis summary
    with st.expander(":scroll: Time series summary", expanded=True):
        st.markdown(st.session_state["ts_summary"])

    # plot time series
    ts_df = pd.DataFrame(st.session_state["ts_json"])
    with st.expander(":chart_with_upwards_trend: Time series Plots", expanded=True):
        st.markdown("#### Time Series Plot")
        plot_line(ts_df, "Time Series Value", "Time Series Movements")

        # plot key stats series
        if st.session_state["key_stats_vectors"] is not None:
            st.markdown("#### Key Statistics Plot")
            for key, item in st.session_state["key_stats_vectors"].items():
                plot_line(pd.DataFrame(item), "Key Stats Values", key)
else:
    st.markdown("Please generate an email to populate this section.")
    st.markdown("")

# button to clear results and download PDF
if st.session_state["llm_email"] is not None:
    col1, col2 = st.columns([0.18, 0.22])
    with col1:
        st.button(":wastebasket: Clear results", on_click=clear_results)
    with col2:
        input_file_name, pdf_file_name, download_file_name = run_download_query(
            key="llm_email", file_name="email"
        )
        with open(pdf_file_name, "rb") as file:
            st.download_button(
                label=":arrow_down: Download PDF",
                data=file,
                file_name=download_file_name,
            )

# footnote
show_footer()
