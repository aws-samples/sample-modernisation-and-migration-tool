"""
Helper function for creating the prompt
"""

from langchain import PromptTemplate


def classify_email_prompt() -> PromptTemplate:
    """
    Create a prompt template for LLM
    email_type: str
        Type of email to generate

    Returns
    -------
    PromptTemplate
        Prompt template in the LangChain format
    """

    PROMPT = """\n\nHuman: You are an expert AI assistant communicating with human. The human is a account holder at British Gas who is interested in a response to their email.
Given human email select one of the following five categories. Only return the name of one category.
Meter Reading. Select this category if the human question is related to meter readings.
Bill request. Select this category if the human question is related to bill copy requests.
Payment request. Select this action if the human question is related to making a payment.
Moving home. Select this action if the human question is related to moving home.
Other category. Select this action if the human question is completely unrelated to the email database with customer issues and complaints.
email:
{email}
\n\nAssistant:
"""  # noqa: E501
    return PromptTemplate(
        input_variables=["email"],
        template=PROMPT,
    )


def create_email_generation_prompt(email_type: str) -> PromptTemplate:
    """
    Create a prompt template for LLM
    email_type: str
        Type of email to generate

    Returns
    -------
    PromptTemplate
        Prompt template in the LangChain format
    """

    if "Meter Reading" in email_type:
        PROMPT = """\n\nHuman: You are an expert AI assistant in generating responses to customers for British Gas related to meter readings. 
        I want you to respond to this customer email using only the data in the email. 

Below are the attributes and the related descriptions of the attributes the email may contain.  In order to process the email we must have all the required attributes.

The attributes are presented as a list below within [] with the name and description separated by a colon e.g. Account Number: Unique Identifier related to the account

If the partner attribute field is not empty, if the attribute is present in the email, the partner attribute must also be present

Required Attributes: 

[Meter Reading Date: Date a meter reading took place, Meter Reading: Date a meter reading took place, Meter Number: Unique Identifier of the meter associated to the account']

Possible Attributes: 

[Account Number:Unique Identifier related to the account, Account Holder Name: Names associated with the account, Address: Current Address related to the account, Discrepancy: Possible difference in meter reading estimated by British Gas vs the Account holder's reading, Multi-turn conversations: There may be multiple exchanges before an action is completed]

The attributes may not be presented in the email with their name and should be inferred. 

customer_email:{customer_email}

Respond to the email as a British Gas customer service agent only using the data in the email to respond. If all the required attributes are present respond with the response in the '', replace everything in the () with the attribute found in the customer email.

'Thanks for replying with your meter reading details on (meter_reading_date) meter reading: (meter_reading), meter_number: (meter_number). We have successfully updated your meter readings'

If all the required attributes are not present respond with the response in the '', replace the () with the required attributes missing from the customer email.

'We are unable to update your meter reading as we are missing the following fields: (). Please respond to this email with the missing fields'
        \n\nAssistant:
"""  # noqa: E501
    # prompt template

    elif "Bill Requests" in email_type:
        PROMPT = """
"""

    elif "Make Payments" in email_type:
        PROMPT = """
"""
    elif "Moving Home" in email_type:
        PROMPT = """
"""
    else:
        PROMPT = """
        """
    return PromptTemplate(
        template=PROMPT,
        input_variables=["customer_email"],
    )
