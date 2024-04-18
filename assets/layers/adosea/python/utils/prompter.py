import re


def clean_json(string):
    string = re.sub(",[ \t\r\n]*}", "}", string)

    return string.replace("\n", "")


def remove_last_dot(text: str) -> str:
    if text.endswith("."):
        text = text[:-1]
    return text


def create_email_generation_prompt():  # TODO replace the below prompt with a correct prompt that responds to user
    ### PROMPT

    return """\n\nHuman: You are an expert AI assistant in generating customer query emails from customers of British Gas to their customer service related to meter readings. I want you to generate 25 random and varied customer emails with queries related to meter readings. 

Below are the attributes and the related descriptions of the attributes the email may contain.  Every email must contain all of the required attributes and every email may or may not contain any of the possible attributes 

The attributes will be presented as a list within [] with the name and description separated by a colon e.g. Account Number: Unique Identifier related to the account

If the partner attribute field is not empty, if the attribute is present in the email, the partner attribute must also be present

Required Attributes: 

[Meter Reading Date: Date a meter reading took place, Meter Reading: Date a meter reading took place, Meter Number: Unique Identifier of the meter associated to the account']

Possible Attributes: 

[Account Number:Unique Identifier related to the account, Account Holder Name: Names associated with the account, Address: Current Address related to the account, Discrepancy: Possible difference in meter reading estimated by British Gas vs the Account holder's reading, Multi-turn conversations: There may be multiple exchanges before an action is completed]

\n\nAssistant:
"""  # noqa: E501
