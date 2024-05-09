"""
Helper function for creating the prompt
"""

from typing import Dict

from langchain import PromptTemplate

INSTRUCTIONS = """Understand my needs - Express interest by using probing questions and asking the customer to elaborate where necessary. Speak in the customer's language and avoid internal jargon.

Help me decide simply - Be clear by explaining any legal words or unknown definitions. Solve the customer's query before making any offers.

Set me up - Provide clear instructions and summarize what you've done for the customer.

Look after me - Thank the customer continually and explain that you're here to help. Reassure unhappy customers of better service in the future.

Make me feel welcome - Use a warm and welcoming tone. Reinforce a positive experience at the end of the interaction.

The key points emphasized are using clear language, solving the customer's issue, providing excellent follow-up, expressing empathy, and ending on a positive note to retain customers."""

def create_few_shots(images:[],file_names:[], readings:Dict={"gas_meter_1.jpg":"22627.336","gas_meter_2.jpeg":"00005.901","gas_meter_3.jpeg":"0122","electricity_meter_4.jpeg":"00025"}):

    return f""" <example 1>

    Image:
    <image> {images[0]} </image>

    Output:
    <output> Meter reading is {readings[file_names[0]]} </output>

    </example 1>

    <example 2>

    Image:
    <image> {images[1]} </image>

    Output:
    <output> Meter reading is {readings[file_names[1]]} </output>

    </example 2>

    <example 3>

    Image:
    <image> {images[2]} </image>

    Output:
    <output> Meter reading is {readings[file_names[2]]} </output>

    </example 3>

    <example 4>

    Image:
    <image> {images[3]} </image>

    Output:
    <output> Meter reading is {readings[file_names[3]]} </output>

    </example 4>
    """


def classify_email_prompt() -> PromptTemplate:
    """
    Create a prompt template for LLM to classify the initial email into a category

    Returns
    -------
    PromptTemplate
        Prompt template in the LangChain format
    """

    PROMPT = """\n\nHuman: You are an expert AI assistant communicating with a human. The human is an account holder at British Gas who is interested in a response to their email.
Given a human email select one of the following five categories. Only return the name of one category.
Meter Reading. Select this category if the human question is related to meter readings.
Bill Request. Select this category if the human question is related to bill copy requests.
Make Payment. Select this category if the human question is related to making a payment.
Moving Home. Select this category if the human question is related to moving home.
Other category. Select this category if the human question is completely unrelated to the email database with customer issues and complaints.
<email>
{email}
</email>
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
        I want you to respond to this customer email using only the data in the email or any images the email may contain.

Below are the attributes and the related descriptions of the attributes the email may contain.  In order to process the email we must have all the required attributes.

The attributes are presented as a list below within [] with the name and description separated by a colon e.g. Account Number: Unique Identifier related to the account

If the partner attribute field is not empty, if the attribute is present in the email, the partner attribute must also be present

Required Attributes:

[Meter Reading Date: Date a meter reading took place, Meter Reading: Date a meter reading took place]
]

Possible Attributes:

[Account Number:Unique Identifier related to the account, Account Holder Name: Names associated with the account, Address: Current Address related to the account, Discrepancy: Possible difference in meter reading estimated by British Gas vs the Account holder's reading, Multi-turn conversations: There may be multiple exchanges before an action is completed, Meter Number: Unique Identifier of the meter associated to the account']


The attributes may not be presented in the email with their name and should be inferred.

<customer email> {customer_email} </customer email>

<images> {images} </images>

<image reading examples>

{few_shots}
</image reading examples>

Respond to the email as a British Gas customer service agent only using the data in the email to respond.  If all the required attributes are present respond with a positive email confirming their meter reading has been noted in our database.
If some of the required attributes are missing respond with a negative email confirming their meter reading has not been updated in our database and ask them to confirm the missing attributes.

You should write the email using the below guidelines

<guidelines>
{instructions}
</guidelines>
        \n\nAssistant:
"""  # noqa: E501
    # prompt template

    elif "Bill Request" in email_type:
        PROMPT = """"""

    elif "Make Payment" in email_type:
        PROMPT = """
        """
    elif "Moving Home" in email_type:
        PROMPT = """
        Human: You are an expert AI assistant in generating responses to customers for British Gas related to Home moves.
        I want you to respond to this customer email using only the data in the email.
Below are the attributes and the related descriptions of the attributes the email may contain.  In order to process the email we must have all the required attributes.
The attributes are presented as a list below within [] with the name and description separated by a colon e.g. Account Number: Unique Identifier related to the account
If the partner attribute field is not empty, if the attribute is present in the email, the partner attribute must also be present
Required Attributes:
[Moving Date: The last day of service at their current address or the first day of service at the new address, Meter Reading: Date a meter reading took place,Address: Current Address related to the account, Bank Details: Bank account number and sort code to be charged]
Possible Attributes:
[Account Number:Unique Identifier related to the account, Account Holder Name: Names associated with the account,]
The attributes may not be presented in the email with their name and should be inferred.
<customer email> {customer_email} </customer email>
Respond to the email as a British Gas customer service agent only using the data in the email to respond. If all the required attributes are present respond with a positive email confirming their home move has been noted in our database.
If some of the required attributes are missing respond with a negative email confirming their home move has not been updated in our database and ask them to confirm the missing attributes.

You should write the email using the below guidelines

<guidelines>
{instructions}
</guidelines>
        \n\nAssistant:
"""
    else:
        PROMPT = """
        """
    return PromptTemplate(
        template=PROMPT,
        input_variables=["customer_email", "Image"],
    )
