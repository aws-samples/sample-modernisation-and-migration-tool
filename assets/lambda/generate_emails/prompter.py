"""
Helper function for creating the prompt
"""

from langchain import PromptTemplate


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

    if email_type == "Meter Reading":
        PROMPT = """\n\nHuman: You are an expert AI assistant in generating customer query emails from customers of British Gas to their customer service related to meter readings. I want you to generate 25 random and varied customer emails with queries related to meter readings. 

Below are the attributes and the related descriptions of the attributes the email may contain.  Every email must contain all of the required attributes and every email may or may not contain any of the possible attributes 

The attributes will be presented as a list within [] with the name and description separated by a colon e.g. Account Number: Unique Identifier related to the account

If the partner attribute field is not empty, if the attribute is present in the email, the partner attribute must also be present

Required Attributes: 

[Meter Reading Date: Date a meter reading took place, Meter Reading: Date a meter reading took place, Meter Number: Unique Identifier of the meter associated to the account']

Possible Attributes: 

[Account Number:Unique Identifier related to the account, Account Holder Name: Names associated with the account, Address: Current Address related to the account, Discrepancy: Possible difference in meter reading estimated by British Gas vs the Account holder's reading, Multi-turn conversations: There may be multiple exchanges before an action is completed]

        \n\nAssistant:
"""  # noqa: E501
    # prompt template

    elif email_type == "Bill Requests":
        PROMPT = """Human: You are an expert AI assistant in generating customer query emails from customers of British Gas to their customer service related to requesting copies of their usage bills. I want you to generate 25 random and varied customer emails with queries related to bill requests. The bills can be for Gas, Electricity or both.

Below are the attributes and the related descriptions of the attributes the email may contain.  Every email must contain all of the required attributes and every email may or may not contain any of the possible attributes 

The attributes will be presented as a list within [] with the name and description separated by a colon e.g. Account Number: Unique Identifier related to the account

If the partner attribute field is not empty, if the attribute is present in the email, the partner attribute must also be present

Required Attributes: 

[Account Number:Unique Identifier related to the account, Account Holder Name: Names associated with the account, Bill as of Date: Bill in terms of payment due as of the date of the last invoice] 

Possible Attributes: 

[Address: Current Address related to the account, Multi-turn conversations: There may be multiple exchanges before an action is completed]
"""

    elif email_type == "Make Payments":
        PROMPT = """"Human: You are an expert AI assistant in generating customer query emails from customers of British Gas to their customer service related to customers making a payment on their account. I want you to generate 25 random and varied customer emails with queries related to customers requesting to make a payment. The bills can be for Gas, Electricity or both.

Below are the attributes and the related descriptions of the attributes the email may contain.  Every email must contain all of the required attributes and every email may or may not contain any of the possible attributes 

The attributes will be presented as a list within [] with the name and description separated by a colon e.g. Account Number: Unique Identifier related to the account

If the partner attribute field is not empty, if the attribute is present in the email, the partner attribute must also be present

Required Attributes: 

[Account Number:Unique Identifier related to the account, Account Holder Name: Names associated with the account, Amount Payable: The amount the user would like to pay towards their account/bill, Payment Method:The method of which they would like to complete the bill payment action (credit card, debit card)]

Possible Attributes: 

[Address: Current Address related to the account, Bill as of Date: Bill in terms of payment due as of the date of the last invoice,  Multi-turn conversations: There may be multiple exchanges before an action is completed, Payment details: The associated payment details for payment method they have detailed in the email]
"""
    else:
        PROMPT = """
        Human: You are an expert AI assistant in generating customer query emails from customers of British Gas to their customer service related to customers making a payment on their account. I want you to generate 25 random and varied customer emails with queries related to customers informing British Gas of a home move.

Below are the attributes and the related descriptions of the attributes the email may contain.  Every email must contain all of the required attributes and every email may or may not contain any of the possible attributes 

The attributes will be presented as a list within [] with the name, description and partner attribute separated by a colon e.g. Account Number: Unique Identifier related to the account:.

If the partner attribute field is not empty, if the attribute is present in the email, the partner attribute must also be present

Required Attributes: 

[Account Number:Unique Identifier related to the account:, Account Holder Name: Names associated with the account:, Moving out Date: The last day the user will need service at their current address:, Address: Current Address related to the account:]

Possible Attributes:

[New Address: The address the user will be moving to that will also require service: Moving in Date, Moving in Date:The first day the user will require service at their new address: New Address, Multi-turn conversations: There may be multiple exchanges before an action is completed:]

        """
    return PromptTemplate(
        template=PROMPT,
        input_variables=[],
    )
