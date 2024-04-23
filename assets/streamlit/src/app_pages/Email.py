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
import streamlit as st
from st_pages import hide_pages
from streamlit_extras.switch_page_button import switch_page

path = Path(os.path.dirname(__file__))
sys.path.append(str(path.parent.parent.absolute()))

import components.authenticate as authenticate  # noqa: E402
from components.frontend import show_cover, show_footer  # noqa: E402
from components.model_spec_utils import get_models_specs  # noqa: E402
from components.session_utils import clear_results, run_genai_query  # noqa: E402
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

TITLE = "Centrica Emails"
DESCRIPTION = "Generate Email Response to Customer Emails"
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
st.session_state.setdefault("generation_stats", None)

#########################
#        SIDEBAR
#########################

list_of_buckets = []
bucket = S3.Bucket(BUCKET_NAME)
for obj in bucket.objects.filter(Prefix="Example Emails/"):
    if not obj.key.endswith("/"):
        list_of_buckets.append(str(obj.key).split("/")[-1].rsplit(".", 1)[0])
# sidebar
with st.sidebar:
    st.subheader("Email Inbox")

    # user file uploader
    chosen_email = st.selectbox(
        label="Choose an Email from the list:",
        options=list_of_buckets,
        key="chosen_email",
    )

    # answer generation
    st.subheader("Model & Opinion Level")
    email_type = st.selectbox(
        label="Email Type:",
        options=["Meter Reading", "Bill Requests", "Make Payments", "Home Move"],
        key="email_type",
        help="The required email type to generate emails for.",
    )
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
- **Email**: The required email type to generate emails for.
- **Language model**: which foundation model is used to generate the answer. Various models may have different accuracy and answer latency.
- **Temperature**: temperature controls model creativity. Higher values results in more creative answers, while lower values make them more deterministic.
- **Max email length**: maximum number of characters in the generated email. Longer outputs may require more time to be generated.
"""  # noqa: E501
        )

#########################
#      MAIN APP PAGE
#########################
with st.expander(":bulb: You are interacting with Generative AI enabled system. Expand to show instructions."):
    st.markdown(
        """- This page allows you to generate response emails.
- In the section below, you can edit a suggested email response generated by an LLM.
- You can also find the received email thread from the customer below that.
"""
    )
if chosen_email is not None:
    # submit button
    if st.button(":writing_hand: Generate email"):
        run_genai_query(MODEL_SPECS, ASSISTANT_AVATAR)
    # here goes the proposed email response
    with st.expander(":pencil: Customize the generated email response by the LLM.", expanded=True):
        # TODO: read the pre-generated email from s3 if it exists and fill in the text_area, otherwise show a message to the user to generate the email.
        if st.session_state["email"] is not None:
            st.markdown(st.session_state["email"])
        else:
            st.markdown("Please generate an email to populate this section.")
            st.markdown("")
        # FIXME: this text_area should be filled with generated email.
        LOGGER.info(f"llm email reply: {st.session_state['llm_email']}")
        st.text_area(
            "prompt",
            key="prompt",
            height=500,
            label_visibility="collapsed",
            value=st.session_state["llm_email"],
        )

    body = bucket.Object(f"Example Emails/{chosen_email}.docx").get()["Body"].read()
    file_doc = io.BytesIO(body)
    document = docx.Document(docx=file_doc)
    full_text = ""
    for p in document.paragraphs:
        full_text += p.text
    # here goes the received customer email
    with st.expander(":email: Customer email thread.", expanded=False):
        st.write(full_text)


# button to clear results and download PDF
if st.session_state["llm_email"] is not None:
    col1, col2 = st.columns([0.18, 0.22])
    with col1:
        st.button(":wastebasket: Clear results", on_click=clear_results)

# footnote
show_footer()

"""Your complaint reference number: 

Hello,

I hope this email finds you well.

I'm so sorry to hear about your loss.

I would like to sincerely apologies for the negative experience you had with us. I want to assure you that I have personally taken ownership of your case and will be your dedicated case handler moving forward.

While I cannot change the past, please know that I am fully committed to resolving this matter promptly and efficiently. I understand the importance of addressing your concerns and ensuring a satisfactory resolution.

The purpose of this email is to address the issue you raised regarding the refund amount cheque you received for the account number:.

I understand that you received the cheque in the name of late Mrs. To resolve this matter, I have raised a request with the payments team to reissue the cheque in the name of Mrs. The update regarding the reissuance will be provided to you via email within 10 working days.

If you have any further questions or concerns, please feel free to let me know. I am here to assist you.

If you’d like to find out more about how we handle complaints, please head here

I hope to hear from you soon.
Many Thanks.

Your British Gas team
"""
