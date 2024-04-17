"""
Copyright 2023 Amazon.com, Inc. or its affiliates. All Rights Reserved.

This is AWS Content subject to the terms of the Customer Agreement
----------------------------------------------------------------------
File content:
    Streamlit app: landing page
"""

#########################
#       IMPORTS
#########################

import logging
import os
import sys

import streamlit as st
from dotenv import load_dotenv
from PIL import Image
from st_pages import show_pages_from_config

# for local testing only
if "COVER_IMAGE_URL" not in os.environ:
    load_dotenv()

# Import required AFTER env loading
import components.authenticate as authenticate
from components.frontend import show_cover, show_footer
from components.styling import set_page_styling
from streamlit_extras.switch_page_button import switch_page

LOGGER = logging.Logger("Home-Tab", level=logging.DEBUG)
HANDLER = logging.StreamHandler(sys.stdout)
HANDLER.setFormatter(logging.Formatter("%(levelname)s | %(name)s | %(message)s"))
LOGGER.addHandler(HANDLER)

#########################
#    CHECK LOGIN (do not delete)
#########################

# # check authentication
authenticate.set_st_state_vars()
# st.session_state["authenticated"] = True

#########################
#     COVER & CONFIG
#########################
# titles
COVER_IMAGE = (
    os.environ.get("COVER_IMAGE_URL")
    if "authenticated" in st.session_state and st.session_state["authenticated"]
    else os.environ.get("COVER_IMAGE_LOGIN_URL")
)

TITLE = "Bedrock TimeStory"
DESCRIPTION = "Time Series Analysis by LLM"
PAGE_TITLE = "Bedrock TimeStory"
PAGE_ICON = ":chart_with_upwards_trend:"
# page config
st.set_page_config(
    page_title=PAGE_TITLE,
    page_icon=PAGE_ICON,
    layout="centered",
    initial_sidebar_state=(
        "expanded"
        if "authenticated" in st.session_state and st.session_state["authenticated"]
        else "collapsed"
    ),
)

# page width, form borders, message styling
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
if "authenticated" in st.session_state and st.session_state["authenticated"]:
    show_pages_from_config()

#########################
#        SIDEBAR
#########################

# hide or show sidebar
if st.session_state["authenticated"]:
    st.sidebar.markdown(
        """
        <style>
            [data-testid="stSidebarNav"]::before {
                content: "Tabs";
                margin-left: 20px;
                margin-top: 20px;
                margin-bottom: 20px;
                font-size: 22px;
                font-weight: bold;
                position: relative;
                top: 100px;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )
else:
    st.sidebar.markdown(
        """
        <style>
            [data-testid="collapsedControl"] {
                display: none
            }
        </style>
        """,
        unsafe_allow_html=True,
    )

# instructions
# with st.sidebar:
#    st.success("Please select one of the tabs above")


#########################
#       CONSTANTS
#########################

GENERATED_QRCODES_PATH = "tmp/"

PAGE_CONTENT = """
#### :mag: **Email Response Generation**
"""

#########################
# SESSION STATE VARIABLES
#########################

st.session_state.setdefault("username", "")
st.session_state.setdefault("password", "")
st.session_state.setdefault("new_password", "")
st.session_state.setdefault("new_password_repeat", "")


# Initialize active prompt versions

#########################
#   HELPER FUNCTIONS
#########################


def run_login() -> None:
    """
    Perform login
    """
    LOGGER.log(logging.DEBUG, ("Inside run_login()"))

    # authenticate
    if (st.session_state["username"] != "") & (st.session_state["password"] != ""):
        authenticate.sign_in(st.session_state["username"], st.session_state["password"])

        # check authentication
        if not st.session_state["authenticated"] and st.session_state[
            "challenge"
        ] not in [
            "NEW_PASSWORD_REQUIRED",
            "MFA_SETUP",
            "SOFTWARE_TOKEN_MFA",
        ]:
            st.session_state["error_message"] = (
                "Username or password are wrong. Please try again."
            )
        else:
            st.session_state.pop("error_message", None)

    # ask to enter credentials
    else:
        st.session_state["error_message"] = (
            "Please enter a username and a password first."
        )


def reset_password() -> None:
    """
    Reset password
    """
    LOGGER.log(logging.DEBUG, ("Inside reset_password()"))

    if st.session_state["challenge"] == "NEW_PASSWORD_REQUIRED":
        if (st.session_state["new_password"] != "") & (
            st.session_state["new_password_repeat"] != ""
        ):
            if (
                st.session_state["new_password"]
                == st.session_state["new_password_repeat"]
            ):
                reset_success, message = authenticate.reset_password(
                    st.session_state["new_password"]
                )
                if not reset_success:
                    st.session_state["error_message"] = message
                else:
                    st.session_state.pop("error_message", None)
            else:
                st.session_state["error_message"] = "Entered passwords do not match."
        else:
            st.session_state["error_message"] = "Please enter a new password first."


def setup_mfa() -> None:
    """
    Setup MFA
    """
    LOGGER.log(logging.DEBUG, ("Inside setup_mfa()"))

    if st.session_state["challenge"] == "MFA_SETUP":
        if st.session_state["mfa_verify_token"] != "":
            token_valid, message = authenticate.verify_token(
                st.session_state["mfa_verify_token"]
            )
            if token_valid:
                mfa_setup_success, message = authenticate.setup_mfa()
                if not mfa_setup_success:
                    st.session_state["error_message"] = message
                else:
                    st.session_state.pop("error_message", None)
            else:
                st.session_state["error_message"] = message
        else:
            st.session_state["error_message"] = (
                "Please enter a code from your MFA app first."
            )


def sign_in_with_token() -> None:
    """
    Verify MFA Code
    """
    LOGGER.log(logging.DEBUG, ("Inside sign_in_with_token()"))

    if st.session_state["challenge"] == "SOFTWARE_TOKEN_MFA":
        if st.session_state["mfa_token"] != "":
            success, message = authenticate.sign_in_with_token(
                st.session_state["mfa_token"]
            )
            if not success:
                st.session_state["error_message"] = message
            else:
                st.session_state.pop("error_message", None)
        else:
            st.session_state["error_message"] = (
                "Please enter a code from your MFA App first."
            )


#########################
#      MAIN APP PAGE
#########################

# empty line
st.markdown("")

# page if authenticated
if st.session_state["authenticated"]:
    st.info(PAGE_CONTENT)
    switch_page("Email")

# page if password needs to be reset
elif st.session_state["challenge"] == "NEW_PASSWORD_REQUIRED":
    st.warning("Please reset your password to use the app.")
    with st.form("password_reset_form"):
        # password input field
        new_password = st.text_input(
            key="new_password",
            placeholder="Enter your new password here",
            label="New Password",
            type="password",
        )

        # password repeat input field
        new_password_repeat = st.text_input(
            key="new_password_repeat",
            placeholder="Please repeat the new password",
            label="Repeat New Password",
            type="password",
        )

        # reset button
        reset_button = st.form_submit_button("Reset Password", on_click=reset_password)

# page if user need to setup MFA
elif st.session_state["challenge"] == "MFA_SETUP":
    st.warning(
        "Scan the QR code with an MFA application such as [Authy](https://authy.com/) to access the app."
    )

    # generate QR code
    with st.spinner("Generating QR Code..."):
        qrcode_path = authenticate.generate_qrcode(
            url=str(st.session_state["mfa_setup_link"]), path=GENERATED_QRCODES_PATH
        )

    # display QR code
    col1, col2, col3 = st.columns(3)
    with col1:
        st.write(" ")
    with col2:
        image = Image.open(qrcode_path)
        st.image(image, caption="MFA Setup QR Code")
    with col3:
        st.write(" ")

    # token input field
    with st.form("mfa_submit_form"):
        setup_mfa_token = st.text_input(
            key="mfa_verify_token",
            placeholder="Enter the verification code here",
            label="Verification Code",
        )

        # submit button
        mfa_setup_button = st.form_submit_button("Verify Token", on_click=setup_mfa)

# page if user needs to enter MFA token
elif st.session_state["challenge"] == "SOFTWARE_TOKEN_MFA":
    st.warning("Please provide a token from your MFA application.")

    # token input field
    with st.form("password_reset_form"):
        setup_mfa_token = st.text_input(
            key="mfa_token",
            placeholder="Enter the verification code here",
            label="Verification Token",
        )

        # verification button
        mfa_submit_button = st.form_submit_button(
            "Verify Token", on_click=sign_in_with_token
        )

# page if user is logged out
else:
    st.warning("You are logged out, please log in.")

    with st.form("text_input_form"):
        # username input field
        username = st.text_input(
            key="username",
            placeholder="Enter your username here",
            label="Username",
        )

        # password input field
        password = st.text_input(
            key="password",
            placeholder="Enter your password here",
            label="Password",
            type="password",
        )

        # login button
        login_button = st.form_submit_button("Login", on_click=run_login)

# show error message
if "error_message" in st.session_state:
    st.error(st.session_state["error_message"])
    del st.session_state["error_message"]

# footnote
show_footer()
