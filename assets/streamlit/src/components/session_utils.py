"""
Copyright 2023 Amazon.com, Inc. or its affiliates. All Rights Reserved.

This is AWS Content subject to the terms of the Customer Agreement
----------------------------------------------------------------------
File content:
    Helper functions with Streamlit utils
"""

import asyncio
import logging
import os
import sys
from pathlib import Path

import streamlit as st

path = Path(os.path.dirname(__file__))
sys.path.append(str(path.parent.parent.absolute()))

import components.dynamoDB as ddb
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
    st.session_state["email"] = None
    LOGGER.log(logging.DEBUG, ("Clearing results"))


def run_genai_query(model_specs: dict, assistant_avatar: str, action: str) -> None:
    """
    Runs API call to retrieve LLM answer
    """

    if action == "generate_code":
        spinner_message = "Generating code conversion..."
    else:
        spinner_message = "Reading meter values..."

    LOGGER.log(logging.DEBUG, ("Inside run_genai_query()"))
    st.session_state["model_id"] = model_specs[st.session_state["ai_model"]]["MODEL_ID"]

    # generate the answer
    thinking_placeholder = st.empty()
    vertical_space = show_empty_container()
    with thinking_placeholder.container():
        with st.chat_message(name="assistant", avatar=assistant_avatar):
            if st.session_state["input_code"] is not None:
                with st.spinner(spinner_message):
                    asyncio.run(
                        genai_api.invoke_generation(
                            input_code=st.session_state["input_code"],
                            input_coding_language=st.session_state["input_language"],
                            output_coding_language=st.session_state["output_language"],
                            instructions=st.session_state["instructions"],
                            few_shot_examples=st.session_state["few_shots"],
                            template=st.session_state["input_template"],
                            action=action,
                            model_id=st.session_state["model_id"],
                            temperature=float(st.session_state["temperature"]),
                            access_token=st.session_state["access_token"],
                        )
                    )

            else:
                st.session_state["llm_code_response"] = PLACEHOLDER_TEXT

        thinking_placeholder.empty()
        vertical_space.empty()


def run_update_query() -> None:
    """
    Runs API call to retrieve LLM answer
    """

    LOGGER.log(logging.DEBUG, ("Inside run_update_query()"))

    # generate the answer
    thinking_placeholder = st.empty()
    vertical_space = show_empty_container()
    with thinking_placeholder.container():
        if st.session_state["category"] is not None:
            with st.spinner("Updating Tables..."):
                asyncio.run(
                    ddb.invoke_update(
                        category=st.session_state["category"],
                        possible_attributes=st.session_state["possible_attributes"],
                        required_attributes=st.session_state["required_attributes"],
                        instructions=st.session_state["instructions"],
                        few_shot_examples=st.session_state["few_shots"],
                        access_token=st.session_state["access_token"],
                    )
                )

        # else:
        # st.session_state["llm_email"] = PLACEHOLDER_TEXT

        thinking_placeholder.empty()
        vertical_space.empty()


def run_generation() -> None:
    """
    Runs API call to retrieve LLM answer
    """

    LOGGER.log(logging.DEBUG, ("Inside run_generation_query()"))

    # generate the answer
    thinking_placeholder = st.empty()
    vertical_space = show_empty_container()
    with thinking_placeholder.container():
        if st.session_state["category"] is not None:
            with st.spinner("Updating Tables..."):
                asyncio.run(
                    ddb.invoke_update(
                        category=st.session_state["category"],
                        possible_attributes=st.session_state["possible_attributes"],
                        required_attributes=st.session_state["required_attributes"],
                        instructions=st.session_state["instructions"],
                        few_shot_examples=st.session_state["few_shots"],
                        access_token=st.session_state["access_token"],
                    )
                )

        # else:
        # st.session_state["llm_email"] = PLACEHOLDER_TEXT

        thinking_placeholder.empty()
        vertical_space.empty()
