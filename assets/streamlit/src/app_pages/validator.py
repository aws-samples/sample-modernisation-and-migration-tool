import logging
import os
import sys
from pathlib import Path

import boto3
import streamlit as st
from components.model_spec_utils import get_models_specs
from components.session_utils import run_genai_query
from streamlit_utils.validator import validate_file

LOGGER = logging.Logger("CodeConverter-Tab", level=logging.DEBUG)
HANDLER = logging.StreamHandler(sys.stdout)
HANDLER.setFormatter(logging.Formatter("%(levelname)s | %(name)s | %(message)s"))
LOGGER.addHandler(HANDLER)
S3 = boto3.resource("s3")

COVER_IMAGE = os.environ.get("COVER_IMAGE_URL")
ASSISTANT_AVATAR = os.environ.get("ASSISTANT_AVATAR_URL")
TITLE = ""
DESCRIPTION = ""
PAGE_TITLE = "File Validator"
PAGE_ICON = ":computer:"

path = Path(os.path.dirname(__file__))
sys.path.append(str(path.parent.parent.absolute()))
sys.path.append(str(path.parent.absolute()))

MODELS_DISPLAYED, MODEL_SPECS = get_models_specs(sm_endpoints={}, path=path)


if st.session_state["llm_response"]:
    with st.expander("Generated YAML"):
        st.code(st.session_state["llm_response"], language=st.session_state["output_language"])

    unit_tests = st.file_uploader(
        "Upload your testing scripts here:",
    )

    if st.button(":writing_hand: Validate YAML") and unit_tests:
        extension = st.user_input("Please specify file extension")
        current_file = f"streamlit/converted_files/converted_file.{extension}"
        with open(current_file, "w") as f:
            f.write(st.session_state["llm_response"])
        with st.spinner("Validating..."):
            st.session_state["error_message"] = validate_file(
                unit_tests,
            )
            if st.session_state["error_message"] == "The YAML file has been validated and has no errors":
                st.info(st.session_state["error_message"])
            else:
                st.error(st.session_state["error_message"].split("raise")[-1])

if st.button(":writing_hand: Update YAML"):
    with st.spinner("Translating..."):
        st.session_state["llm_response"] = run_genai_query(MODEL_SPECS, ASSISTANT_AVATAR, action="update_conversion")
        st.code(st.session_state["llm_response"], language=st.session_state["output_language"])
