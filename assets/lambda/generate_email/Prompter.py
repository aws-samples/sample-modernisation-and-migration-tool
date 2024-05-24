"""
Helper function for creating the prompt
"""


from langchain import PromptTemplate

INSTRUCTIONS = """Understand my needs - Express interest by using probing questions and asking the customer to elaborate where necessary. Speak in the customer's language and avoid internal jargon.

Help me decide simply - Be clear by explaining any legal words or unknown definitions. Solve the customer's query before making any offers.

Set me up - Provide clear instructions and summarize what you've done for the customer.

Look after me - Thank the customer continually and explain that you're here to help. Reassure unhappy customers of better service in the future.

Make me feel welcome - Use a warm and welcoming tone. Reinforce a positive experience at the end of the interaction.

The key points emphasized are using clear language, solving the customer's issue, providing excellent follow-up, expressing empathy, and ending on a positive note to retain customers."""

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
Switch Home. Select this category if the human question is related to moving an account from one address to another.
Moving Out. Select this category if the human question is related to moving out of a home.
Moving In. Select this category if the human question is related to moving into a new home.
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


def read_meter_image_prompt(PROMPT)-> PromptTemplate:
    """
    Create a prompt template for LLM to read meter image

    Returns
    -------
    PromptTemplate
        Prompt template in the LangChain format
    """

    PROMPT += "<images> {email_images} </images> " # noqa: E501
    return PromptTemplate(
        input_variables=["email_images"],
        template=PROMPT,
    )


def extract_attributes_prompt(email_type:str) -> PromptTemplate:
    """
    Create a prompt template for LLM to extract attributes from the email

    Returns
    -------
    PromptTemplate
        Prompt template in the LangChain format
    """

    PROMPT_HEADER = """You are an AI assistant who is expert in extracting information from emails.
Carefully read the email given below in <email></email> tags.
Extract attributes listed below in <attributes></attributes> tags from the document.
The answer must contain the extracted attributes in JSON format. Do NOT include any other information in the answer.
If you cannot find the value of the attribute, set the value to null.
If the attribute has multiple values, provide them as a list in this format: ["value1", "value2", "value3"].
If the attribute requires providing a description or free-form text, the value of the attribute must contain this text.
Note that some attributes are not directly stated in the document, but their values are implicitly defined in the text.
Do your best to extract a full value for each requested attribute from the document.
If provided, you must also follow the additional instructions in <instructions></instructions>.
Think step by step. First, summarize your thoughts in 2-3 sentences using <thinking></thinking> tags. Next, output the JSON in <json></json> tags. Do NOT include any other information in the answer. Remember that the response MUST be a valid JSON file.

Human:
<example>
Email:
<email>
I would like to apologize for the delay in the delivery of the ordered goods. Unfortunately, there was a delay due to a technical problem in our warehouse.
Your order 754263 has now been shipped and you should receive the goods within the next 2-3 business days. I ask for your understanding regarding these inconveniences.
Kind regards,
Nikita Schulz
Customer Service ABC GmbH
</email>

Attributes to be extracted:
<attributes>
1. customer_name: name of the customer who wrote the email
2. shipment_delay_complaint: whether the email is from a customer complaining about shipment delays
3. urgency_score: how soon we should react to the customer email on a scale from 0 to 1
</attributes>

Output:
<thinking>
The document mentions the customer name in the email signature: Nikita Schulz. In the email, the customer is complaining about shipment delays. There are no data points that indicate very high urgency, so I will assign a neutral score of 0.5/
</thinking>
<json>
{{
    "customer_name": "Nikita Schulz",
    "shipment_delay_complaint": true,
    "urgency_score": 0.5,
}}
</json>
</example>

Email:
<email> {image_readings} {email} </email>

Attributes to be extracted:
    """

    if "Meter Reading" in email_type:
        PROMPT_TAIL = """
        <attributes>
        1. Meter Reading Date: Date a meter reading took place
        2. Meter Reading: Numerical output of the meter on a given date
        3. Account Number:Unique Identifier related to the account
        4. Account Holder Name: Names associated with the account
        5. Address: Current Address related to the account
        6. Discrepancy: Possible difference in meter reading estimated by British Gas vs the Account holder's reading
        7. Meter Number: Unique Identifier of the meter associated to the account
        8. Case Id: Case number attached to the email conversation
        9. Email date: Date the email was sent
        </attributes>
        """

    elif "Bill Request" in email_type:
        PROMPT_TAIL = """
        <attributes>
        1. Bill Date: Date a bill copy was requested
        2. Case Id: Case number attached to the email conversation
        3. Email date: Date the email was sent
        </attributes>
        """

    elif "Switch Home" in email_type:
        PROMPT_TAIL = """
        <attributes>
        1. Moving Out Date: The last day of service at their current address or the first day of service at the new address
        2. Moving In Date: The last day of service at their current address or the first day of service at the new address
        3. Moving Out Meter Reading: A gas or electric meter reading for moving out
        4. Moving In Meter Reading: A gas or electric meter reading for moving in
        4. Moving Out Address: Current Address related to the account
        5. Moving In Address: New Address related to the account
        5. Bank Details: Bank account number and sort code to be charged
        6. Account Number:Unique Identifier related to the account
        7. Account Holder Name: Names associated with the account
        8. Case Id: Case number attached to the email conversation
        9. Email date: Date the email was sent
        </attributes>
        """

    elif "Moving Out" in email_type:
        PROMPT_TAIL = """
        <attributes>
        1. Moving Date: The last day of service at their current address
        2. Meter Reading: Numerical output of the meter on a given dat
        3. Address: Current Address related to the account
        4. Bank Details: Bank account number and sort code to be charged
        5. Account Number:Unique Identifier related to the account
        6. Account Holder Name: Names associated with the account
        7. Case Id: Case number attached to the email conversation
        8. Email Date: Date the email was sent
        </attributes>
        """

    elif "Moving In" in email_type:
        PROMPT_TAIL = """
        <attributes>
        1. Moving Date: The first day of service at the new address
        2. Meter Reading: Numerical output of the meter on a given dat
        3. Address: Current Address related to the account,
        4. Bank Details: Bank account number and sort code to be charged
        5. Account Number:Unique Identifier related to the account
        6. Account Holder Name: Names associated with the account
        7. Case Id: Case number attached to the email conversation
        8. Email Date: Date the email was sent
        </attributes>
        """

    else:
        PROMPT_TAIL = """
        <attributes>
        1. Moving Date: The last day of service at their current address or the first day of service at the new address
        2. Meter Reading: Numerical output of the meter on a given dat
        3. Address: Current Address related to the account
        4. Bank Details: Bank account number and sort code to be charged
        5. Account Number:Unique Identifier related to the account
        6. Account Holder Name: Names associated with the account
        7. Email date: Date the email was sent
        </attributes>
        """

    PROMPT = PROMPT_HEADER + PROMPT_TAIL
    return PromptTemplate(
        input_variables=["email", "image_readings"],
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

Required Attributes

[Meter Reading Date: Date a meter reading took place, Meter Reading: Numerical output of the meter on a given date]

Possible Attributes:

[Account Number:Unique Identifier related to the account, Account Holder Name: Names associated with the account, Address: Current Address related to the account, Discrepancy: Possible difference in meter reading estimated by British Gas vs the Account holder's reading, Multi-turn conversations: There may be multiple exchanges before an action is completed, Meter Number: Unique Identifier of the meter associated to the account]


The attributes may not be presented in the email with their name and should be inferred.

<customer email> {customer_email} </customer email>

<extracted_attributes> {extracted_attributes} </extracted_attributes>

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
    elif "Switch Home" in email_type:
        PROMPT = """
        <Inputs>
{customer_email}
{extracted_attributes}
{instructions}
</Inputs>

<Instructions Structure>
1. Provide context on the task of responding to a customer email for British Gas related to a home move
2. List the required and possible attributes with descriptions
3. Explain how to identify attributes from the customer email
4. Give instructions on how to respond based on different scenarios:
    a. If moving dates are invalid
    b. If all required attributes are present
    c. If meter reading is missing
    d. If some required attributes are missing
5. Instruct to use the provided guidelines for writing the email response
</Instructions Structure>

<Instructions>
You will be responding to a customer email for British Gas related to a home move. The email will contain attributes about the customer's home move details.

There are required attributes and possible attributes that may be present in the email:

Required Attributes:
[Moving Out Date: The last day of service at their current address; this must be before or on the date the email was sent, Moving in Date: The first day of service at the new address; this must be before or on the date the email was sent, Moving Out Meter Reading: A gas or electric meter reading for moving out, Moving In Meter Reading: A gas or electric meter reading for moving in, Moving Out Address: Current Address related to the account, Moving In Address: New Address related to the account]

Possible Attributes:
[Account Number: Unique Identifier related to the account, Account Holder Name: Names associated with the account, Bank Details: Bank account number and sort code to be charged]

The attributes may not be explicitly labeled in the email. You will need to identify them based on the context and content of the email. The extracted attributes will be provided in XML tags like this:
<extracted_attributes>{extracted_attributes}</extracted_attributes>

Here are the instructions for how to respond:

1. If the Moving Out Date or Moving In Date in the extracted attributes is after the date the email date or the Moving Out Date is in the future:
Ask the customer to initiate the home move process after they have moved into their new address. Inform them that it is quicker to go through the move-in journey on their online account at https://www.britishgas.co.uk/identity/

2. If all the required attributes have a non null value in the extracted attributes:
Respond with a positive confirmation that their home move details have been noted in the database.

3. If the Moving In Meter Reading attribute is null  or the Moving out Meter Reading attribute is null from the extracted attributes:
Respond asking the customer to confirm consent to set up their account with estimated meter readings. Inform them that it is quicker to go through the move-in journey on their online account at https://www.britishgas.co.uk/identity/

4. If any of the other required attributes (Moving Out Date, Moving In Date, Moving Out Address, Moving In Address) are null in the extracted attributes:
Respond with a negative confirmation that their home move details could not be updated in the database. Ask them to provide the missing required attributes. Inform them that it is quicker to go through the move-in journey on their online account at https://www.britishgas.co.uk/identity/

When writing the email response, follow the guidelines provided in the instructions XML tags:
<guidelines>{instructions}</guidelines>

Begin your response with:
<response>

<example>
<customer_email>
Email:

Email Date: 22/03/2024

Hi

My name is Zainab Afolabi, I am moving out of my property on 29/03/2024 my last meter reading is Gas 2221 and Electric 12354. My Address is 21 Nevermore Road, SW3 4ST

Thanks

Zainab
</customer_email>
Output:
<response>
Thank you for contacting British Gas regarding your upcoming home move on 29/05/2024. I understand you have provided your final meter readings of 2221 for gas and 12354 for electricity at your current address of 21 Nevermore Road, SW3 4ST.

Although you have provided all the required details, as your move has not happened yet, we will not be able to process your home move now and encourage you to contact us again after vacating the property.

We appreciate you being a valued British Gas customer. Please feel free to reach out if you have any other queries or concerns regarding your home move or new energy supply. We are here to assist you and ensure a smooth transition.

Thank you again for choosing British Gas. We wish you all the best in your new home!

Sincerely, [Your name] British Gas Customer Service
</response>
</example>

<example>
<customer_email>
Email:

Hi

My name is Zainab Afolabi, I am moving out of my property on 29/03/2024 my last meter reading is Gas 2221 and Electric 12354. My Address is 21 Nevermore Road, SW3 4ST. I am moving on 03/04/2024 to a new address.

Thanks

Zainab
</customer_email>
Output:
<response>
Thank you for contacting British Gas regarding your upcoming home move on 29/05/2024. I understand you have provided your final meter readings of 2221 for gas and 12354 for electricity at your current address of 21 Nevermore Road, SW3 4ST.

Unfortunately you have not provided your new address or the initial meter reads at your new location, so I cannot complete your address switch. It is actually quicker to go through the move-in journey on your online account at https://www.britishgas.co.uk/identity/

We appreciate you being a valued British Gas customer. Please feel free to reach out if you have any other queries or concerns regarding your home move or new energy supply. We are here to assist you and ensure a smooth transition.

Thank you again for choosing British Gas. We wish you all the best in your new home!

Sincerely, [Your name] British Gas Customer Service
</response>
</example>
</Instructions>"""

    elif "Moving Out" in email_type:
        PROMPT = """
<Inputs>
{customer_email}
{extracted_attributes}
{instructions}
</Inputs>

<Instructions Structure>
1. Provide context on the task (responding to a British Gas customer email about a home move)
2. List out the required attributes and their descriptions
3. Explain how to identify attributes in the email content
4. Give instructions on how to respond based on which attributes are present/missing
5. Provide guidelines for writing the response email
</Instructions Structure>

<Instructions>
You will be responding to a customer email for British Gas related to a home move request. The email content and any extracted attributes will be provided.

Here are the required attributes for processing a home move request:
[Moving Date: The last day of service at their current address or the first day of service at the new address; this must be before or on the date the email was sent, Meter Reading: Numerical output of the meter on a given date, Address: Current Address related to the account]

The attributes may not be explicitly labeled in the email. You will need to identify them based on the descriptions. For example, a date mentioned could be the Moving Date or Meter Reading date based on the context.

Once you have reviewed the email content and any extracted attributes, follow these instructions for responding:

<thinking>
Check if the Moving Date is present and is before or on the date the email was sent. If not, ask the customer to initiate the home move request after they have moved out.

Check if the Meter Reading attribute is present. If not, ask the customer to confirm consent to use estimated meter readings for closing their account. If they do not consent, ask them to provide the final meter readings.

Check if the Address attribute is present for their current address.

If all required attributes are present, you can confirm that their home move has been processed and provide details on the final bill and any credit being refunded.

If any required attributes are missing, you cannot process the home move request. Let the customer know which attributes are missing so they can provide that information.
</thinking>

Here are the instructions for how to respond:

1. If the Moving Date in the extracted attributes is after the date the email date or the Moving Date is in the future:
Ask the customer to initiate the home move process after they have moved into their new address

2. If all the required attributes (Moving Date, Meter Reading, Address) are present in the extracted attributes:
Respond with a positive email confirming their home move has been noted in our database and their account closed. Let them know their final bill will be issued within 6 weeks, and any credit in the account will be transferred to you within 5 working days after the final bill is issued

3. If the Meter Reading attribute is missing from the extracted attributes:
Respond asking the customer to confirm consent to close their account with estimated meter readings.

4. If any of the other required attributes (Moving Date, Address) are missing from the extracted attributes:
Respond with a negative confirmation that their home move details could not be updated in the database

When writing the email response, follow the guidelines provided in the instructions XML tags:
<guidelines>{instructions}</guidelines>

Begin your response with:
<response>

<customer_email>
Email:

Email Date: 22/03/2024

Hi

My name is Zainab Afolabi, I am moving out of my property on 29/03/2024 my last meter reading is Gas 2221 and Electric 12354. My Address is 21 Nevermore Road, SW3 4ST

Thanks

Zainab
</customer_email>
Output:
<response>
Thank you for contacting British Gas regarding your upcoming home move on 29/05/2024. I understand you have provided your final meter readings of 2221 for gas and 12354 for electricity at your current address of 21 Nevermore Road, SW3 4ST.

Although you have provided all the required details, as your move has not happened yet, we will not be able to process your home move now and encourage you to contact us again after vacating the property.

We appreciate you being a valued British Gas customer. Please feel free to reach out if you have any other queries or concerns regarding your home move or new energy supply. We are here to assist you and ensure a smooth transition.

Thank you again for choosing British Gas. We wish you all the best in your new home!

Sincerely, [Your name] British Gas Customer Service
</response>
</example>
</Instructions>"""

    elif "Moving In" in email_type:
        PROMPT = """
        <Inputs>
{customer_email}
{extracted_attributes}
{instructions}
</Inputs>

<Instructions Structure>
1. Provide context on the task of responding to a customer email for British Gas related to a home move
2. List the required and possible attributes with descriptions
3. Explain how to identify attributes from the customer email
4. Give instructions on how to respond based on which attributes are present/missing
5. Provide guidelines for writing the response email
</Instructions Structure>

<Instructions>
You are an AI assistant tasked with generating responses to customer emails for British Gas related to home moves. Here are the steps to follow:

1. Read the provided <customer email>{customer_email}</customer email>
2. Identify the attributes present in the email based on the following list:

Required Attributes:
[Moving Date: The first day of service at the new address; this must be before or on the date the email was sent, Meter Reading: Numerical output of the meter on a given date, Address: Current address related to the account]

Possible Attributes:
[Account Number: Unique identifier related to the account, Account Holder Name: Names associated with the account, Bank Details: Bank account number and sort code to be charged]

The attributes may not be labeled explicitly in the email. You will need to infer them from the content.

3. The attributes you identified will be provided in: <extracted_attributes>{extracted_attributes}</extracted_attributes>

4. Respond to the email based on the following conditions:

If the Moving Date is after the Email Date or the Moving Date is in the future, ask the customer to initiate the home move after they have moved in.

If all the required attributes (Moving Date, Meter Reading, Address) are present, respond with a positive email confirming their home move has been noted and encourage them to set up a direct debit at www.britishgas.co.uk/set_up_dd.

If the Meter Reading attribute is not present, respond asking the customer to confirm consent to set up with estimated reads.

If the Meter Reading attribute is not present and they do not consent to estimated reads, ask them to reply when they have their first meter reads.

If any of the required attributes are missing, respond with a negative email stating their home move has not been updated and ask them to provide the missing information.

5. Write the response email following the guidelines provided in: <guidelines>{instructions}</guidelines>

Please begin writing the response email inside <response> tags, following the instructions carefully.
<customer_email>
Email:

Email Date: 22/03/2024

Hi

My name is Zainab Afolabi, I am moving out of my property on 29/03/2024 my last meter reading is Gas 2221 and Electric 12354. My Address is 21 Nevermore Road, SW3 4ST

Thanks

Zainab
</customer_email>
Output:
<response>
Thank you for contacting British Gas regarding your upcoming home move on 29/05/2024. I understand you have provided your final meter readings of 2221 for gas and 12354 for electricity at your current address of 21 Nevermore Road, SW3 4ST.

Although you have provided all the required details, as your move has not happened yet, we will not be able to process your home move now and encourage you to contact us again after vacating the property.

We appreciate you being a valued British Gas customer. Please feel free to reach out if you have any other queries or concerns regarding your home move or new energy supply. We are here to assist you and ensure a smooth transition.

Thank you again for choosing British Gas. We wish you all the best in your new home!

Sincerely, [Your name] British Gas Customer Service
</response>
</example>
</Instructions>
"""
    else:
        PROMPT = """
        """
    return PromptTemplate(
        template=PROMPT,
        input_variables=["customer_email", "extracted_attributes", "instructions","system_checks"],
    )
