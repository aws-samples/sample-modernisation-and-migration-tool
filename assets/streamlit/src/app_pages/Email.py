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
    UPLOADER_TOOLTIP,
    USER_CODE_TOOLTIP,
)
from components.data_loader_utils import process_user_data
from components.frontend import show_cover, show_footer  # noqa: E402
from components.model_spec_utils import get_models_specs  # noqa: E402
from components.plot_utils import plot_line
from components.session_utils import clear_results, run_genai_query  # noqa: E402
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

st.session_state.setdefault(
    "ai_model", MODELS_DISPLAYED[MODELS_DISPLAYED.index("Bedrock: Claude 3 Sonnet")]
)

LOGGER.log(logging.DEBUG, (f"ai_model selected: {st.session_state['ai_model']}"))

st.session_state.setdefault("llm_email", None)
st.session_state.setdefault("email", None)
st.session_state.setdefault("generation_stats", None)

#########################
#        SIDEBAR
#########################

# sidebar
with st.sidebar:
    st.subheader("Email Inbox")

    # user file uploader
    chosen_email = st.selectbox(
        label="Choose an Email from the list:",
        options=(
            "Complaint - 09270199",
            "Complaint - 09708671",
            "Complaint - 10206896",
            "Complaint - 10295558",
            "Complaint - 11043444",
            "Complaint - 09332884",
            "Complaint - 11669502",
            "Enquiry - 10937090",
            "Enquiry - 11391307",
            "Enquiry - 11840441",
            "Enquiry- 11800765",
            "Meter Read 1",
            "Meter Read 2",
        ),
        key="chosen_email",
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
with st.expander(
    ":bulb: You are interacting with Generative AI enabled system. Expand to show instructions."
):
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
    with st.expander(
        ":pencil: Customize the generated email response by the LLM.", expanded=True
    ):
        st.text_area(
            "prompt",
            key="prompt",
            height=500,
            label_visibility="collapsed",
            value="""Your complaint reference number: 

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
""",
        )
    with st.expander(":email: Customer email thread.", expanded=False):
        st.markdown(
            """Hi Team,  
Please deal with below case related to NEP account.  
Thanks  

Original Text  
  
From:   
To: CUSTOMERCOMPLAINTS_INPUT@BRITISHGAS.CO.UK  
CC:  
Sent: 03.01.24 16:36:31  
Subject: Your British Gas Complaint  
Lead Id: 3459960  
Creation Time: 2024-01-03T16:36:23.49053197Z  
Channel: Digital  
Type: help-&-support  
Brand: British Gas  
Salutation: NA  
First Name:   
Last Name:   
Email:   
Contact Number:   
Product: Meters  
Category: Make a complaint-Monthly or quarterly  
Query: My late mother, Mrs passed away in December 2022. Myself and my brother as executors have had the bills made out to us since then under account no:. The house is unoccupied and is currently being sold. We have today (03/01/2024) received a refund cheque to close the old account after it has transferred to a new system account:. The cheque was unhelpfully made out to Mrs (deceased) and we obviously cannot do anything with a cheque like that. I tried to call but the lines were too busy and I tried the online chat to be told after waiting 1.5 hours to call the number or try the online chat! Inappropriately, the online chat agent made statements along the lines of "may the almighty give you strength". I did, in the end manage to talk to very helpful staff on the British Gas bereavement line, and who were able to resolve the issue. I only called the bereavement team out of desperation to talk to a real person as your website links and chat agents seem to be useless / incompetent. It may improve your reputation as a company if you had enough real people to be on the end of a phone rather than some AI bot that can give quite frankly insulting answers.  
Your preferred contact option is email  
cancelServices: false  
priorityServicesRegisterOptIn: false  
gasMeterRead:  
economySevenNormalElecReading:  
energyPaymentMethod: newBankAccountDetails  
forwardingAddressIsUK: true  
accountPrefix:  
executorMoveOutDate:  
isApplyingForProbate: false  
useSamePaymentDetailsForServicesAndEnergy: true  
acceptEnergyDDGuarantee: false  
caseType:  
elecMeterRead:  
homeServicesAtProperty:  
textphoneNumber:  
energySuppliedAtProperty: false  
formSubmittedByThirdParty: false  
economySevenlowElecReading:  
relationshipToProperty:  
useNewBillingAddress: false  
endServicesDate:  
isEconomySevenMeter: false  
acceptServicesDDGuarantee: false  
Address:  
House Number:   
Address Line1:   
Postal Town:   
County:   
Postcode:   
DIGENGCMP  
  
Admin Reply to the customer   
Hello,  
  
We’ve received your email and aim to be in touch within the next 10 working days.  
  
If you need to chat to us in the meantime, the quickest and easiest way to get through is on live chat, where you can find us Monday to Friday, 9am to 5pm.  
  
Chat to us  
  
Thank you for your patience.  
Your British Gas team"""
        )


if st.session_state["email"] is not None:
    # time series analysis summary
    st.markdown(st.session_state["email"])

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

# footnote
show_footer()
