"""
Copyright 2023 Amazon.com, Inc. or its affiliates. All Rights Reserved.

This is AWS Content subject to the terms of the Customer Agreement
----------------------------------------------------------------------
File content:
    Helper functions with Streamlit utils
"""

import asyncio
import base64
import datetime
import logging
import os
import subprocess
import sys
from pathlib import Path

import streamlit as st

path = Path(os.path.dirname(__file__))
sys.path.append(str(path.parent.parent.absolute()))

import components.genai_api as genai_api  # noqa: E402
from components.constants import PLACEHOLDER_TEXT
from components.frontend import show_empty_container  # noqa: E402

LOGGER = logging.Logger("Email-Tab", level=logging.DEBUG)
HANDLER = logging.StreamHandler(sys.stdout)
HANDLER.setFormatter(logging.Formatter("%(levelname)s | %(name)s | %(message)s"))
LOGGER.addHandler(HANDLER)


def reset_session_state(page_name: str) -> None:
    """
    Reset st.session_state variables

    Parameters
    ----------
    page_name : str
        Name of the current UI page
    """

    st.session_state.setdefault("last_page", "None")

    st.session_state["current_page"] = page_name
    if st.session_state["current_page"] != st.session_state["last_page"]:
        for key in st.session_state.keys():
            if key not in [
                "authenticated",
                "access_token",
                "css_code",
                "user_id",
                "user_cognito_groups",
                "selected_prompt",
            ]:
                del st.session_state[key]

    st.session_state["last_page"] = page_name


def clear_results() -> None:
    """
    Clears results
    """
    st.session_state["ts_json"] = None
    st.session_state["ts_summary"] = None
    st.session_state["generation_stats"] = None
    LOGGER.log(logging.DEBUG, ("Clearing results"))


def run_genai_query(model_specs: dict, assistant_avatar: str) -> None:
    """
    Runs API call to retrieve LLM answer
    """

    LOGGER.log(logging.DEBUG, ("Inside run_genai_query()"))
    st.session_state["model_id"] = model_specs[st.session_state["ai_model"]]["MODEL_ID"]

    # generate the answer
    thinking_placeholder = st.empty()
    vertical_space = show_empty_container()
    with thinking_placeholder.container():
        with st.chat_message(name="assistant", avatar=assistant_avatar):
            if st.session_state["user_processed_data"] is not None:
                print(st.session_state["stat_functions"])
                with st.spinner("Generating summary content..."):
                    idx_start = int(st.session_state["first_index"])
                    idx_end = int(st.session_state["last_index"])
                    user_data = st.session_state["user_processed_data"]
                    filtered_user_data = user_data.loc[idx_start:idx_end].reset_index(
                        drop=True
                    )
                    stat_functions_list = list()
                    for _, v in st.session_state["stat_functions"].items():
                        if len(v["code"]) > 0:
                            stat_functions_list.append(v)
                    st.session_state["email_params"] = {
                        "user_processed_data": filtered_user_data.to_json(),
                        "time_series_stats": stat_functions_list,
                        "user_prompt": st.session_state["prompt"],
                    }
                    asyncio.run(
                        genai_api.invoke_generation(
                            email_params=st.session_state["email_params"],
                            model_id=st.session_state["model_id"],
                            output_length=int(st.session_state["output_length"]),
                            temperature=float(st.session_state["temperature"]),
                            access_token=st.session_state["access_token"],
                        )
                    )

            else:
                st.session_state["llm_email"] = PLACEHOLDER_TEXT

        thinking_placeholder.empty()
        vertical_space.empty()


def run_download_query(  # noqa: C901
    key: str, file_name: str = "text", session_state: dict = st.session_state
) -> str:
    """
    Runs API call to generate and download PDF
    """

    # build the document
    file_content = f"# Generated Content\n{session_state[key]}"
    separator = """\n\n---\n\n"""

    # add TS plots
    ts_line_plot = "![](ts_line_plot.png)"
    ts_bar_plot = "![](ts_bar_plot.png)"
    file_content = file_content.replace(
        "### News Summary",
        f"#### Diagrams\n{ts_line_plot}\n{ts_bar_plot}\n\n",
    )

    # add time and cost
    if session_state["llm_email"] != PLACEHOLDER_TEXT:
        file_content += f"{separator}## Meta-Data\n"
        if (
            "generation_stats" in session_state
            and session_state["generation_stats"] is not None
        ):
            file_content += "### Generation Stats\n"
            generation_time = float(
                session_state["generation_stats"]["generation_time"]
            )
            if generation_time < 60:
                generation_time = f"{generation_time:.0f} seconds"
            else:
                generation_time = f"{generation_time // 60:.0f} minutes {generation_time % 60:.0f} seconds"
            generation_cost = session_state["generation_stats"]["generation_cost"]
            file_content += f"- Time to generate the email: {generation_time}\n"
            file_content += (
                f"- Estimated cost of email generation: ${generation_cost:.2f}\n\n"
            )

    # add input params
    if session_state["llm_email"] != PLACEHOLDER_TEXT:
        file_content += "### Model Parameters\n"
        file_content += f"- Language model: {session_state['ai_model']}\n- Temperature: {session_state['temperature']}\n"  # noqa: E501
        file_content += "### Input Data\n"
        file_content += f"{dict_to_bullets(session_state['email_params'])}\n"

    # file names
    input_file_name = f"{file_name}.md"
    pdf_file_name = f"{file_name}.pdf"
    download_file_name = (
        f"{file_name}-{datetime.datetime.now().strftime('%Y%m%d-%H%M%S')}.pdf"
    )

    # save Markdown
    with open(f"{input_file_name}", "w") as f:
        f.write(file_content)

    # PDF params
    footer_text = "AI-Generated Content,,Page {page}"
    header_text = "AWS Generative AI Innovation Center,,{date}"

    # convert to PDF
    command_args = [
        "mdpdf",
        "-o",
        pdf_file_name,
        "--footer",
        footer_text,
        "--header",
        header_text,
        input_file_name,
    ]

    subprocess.run(
        command_args,
        stderr=subprocess.STDOUT,
    )

    return input_file_name, pdf_file_name, download_file_name


def img_to_html(img_path: str) -> str:
    """
    Convert local image to HTML code (to be displayed in Markdown)
    """
    img_bytes = Path(img_path).read_bytes()
    encoded = base64.b64encode(img_bytes).decode()
    return f"<img src='data:image/png;base64,{encoded}' class='img-fluid' width='100%'>"


def dict_to_bullets(dic: dict) -> str:
    """
    Converts a dictionary to a list of bullet points
    """
    return "\n".join([f"- {k}: {v}" for k, v in dic.items()])


def make_clickable_both(val):
    name, url = val.split("#")
    return f'<a target="_blank" href="{url}">{name}</a>'
