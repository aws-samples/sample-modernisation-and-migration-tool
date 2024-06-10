"""
Helper function for creating the prompt
"""

from langchain import PromptTemplate


def classify_email_prompt() -> PromptTemplate:
    """
    Create a prompt template for LLM to classify the initial email into a category

    Returns
    -------
    PromptTemplate
        Prompt template in the LangChain format
    """

    PROMPT = """\n\nHuman: You are an expert AI assistant communicating with a human. The human is an account holder at British Gas who is interested in a response to their email.
Given a human email select one of the following categories. Only return the name of one category.
Meter Reading. Select this category if the human question is related to meter readings.
Bill Request. Select this category if the human question is related to bill copy requests.
Make Payment. Select this category if the human question is related to making a payment.
Switch Home. Select this category if the human question is related to moving an account from one address to another.
Moving Out. Select this category if the human question is related to moving out of a home.
Moving In. Select this category if the human question is related to moving into a new home.
Complaints. Select this category if the human email is a complaint or the customer wants to make a complaint or the customer is expressing dissatisfaction.
Other category. Select this category if the human question is completely unrelated to the email database.
<email>
{email}
</email>
\n\nAssistant:
"""  # noqa: E501
    return PromptTemplate(
        input_variables=["email"],
        template=PROMPT,
    )


def read_meter_image_prompt(PROMPT) -> PromptTemplate:
    """
    Create a prompt template for LLM to read meter image

    Returns
    -------
    PromptTemplate
        Prompt template in the LangChain format
    """

    PROMPT += "<images> {email_images} </images> "  # noqa: E501
    return PromptTemplate(
        input_variables=["email_images"],
        template=PROMPT,
    )


def extract_attributes_prompt() -> PromptTemplate:
    """
    Create a prompt template for LLM to extract attributes from the email

    Returns
    -------
    PromptTemplate
        Prompt template in the LangChain format
    """

    PROMPT = """You are an AI assistant who is expert in extracting information from emails.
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
    <attributes>
        {attributes}
        </attributes>
    """
    return PromptTemplate(
        input_variables=["email", "image_readings", "attributes"],
        template=PROMPT,
    )


def create_email_generation_prompt2(email_type: str) -> PromptTemplate:
    PROMPT = """<Instructions>You are an AI assistant who is expert in replying to customer service emails. You will be responding to a customer email for British Gas related to a {email_type}. The email will contain attributes about the customer's {email_type} details.

There are required attributes and extracted attributes that may be present in the email or the extracted attributes.
The attributes may not be explicitly labeled in the email. You will need to identify them based on the context and content of the email.
The required attributes will be provided in XML tags of required_attributes. The extracted attributes will be provided in XML tags of extracted_attributes.

Here are the instructions for how to respond:
<response_instructions>{response_instructions}</response_instructions>

When writing the email response, follow the guidelines provided in the guidelines XML tags:
<guidelines>{instructions}</guidelines>
</Instructions>

Required Attributes:
<required_attributes>{required_attributes}</required_attributes>

Extracted Attributes:
<extracted_attributes>{extracted_attributes}</extracted_attributes>

{few_shot_examples}

<customer_email>{customer_email}</customer_email>
Output:
Here is the response email:
"""

    return PromptTemplate(
        template=PROMPT,
        input_variables=[
            "customer_email",
            "extracted_attributes",
            "instructions",
            "email_type",
            "response_instructions",
            "few_shot_examples",
            "required_attributes",
        ],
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
        PROMPT = """You are an expert AI assistant in generating responses to customers for British Gas related to meter readings.
I want you to respond to this customer email using only the data in the email or any images the email may contain.

There are required attributes and possible attributes that may be present in the email:

Required Attributes:
<required_attributes>
{required_attributes}
</required_attributes>

Possible Attributes:
<possible_attributes>
{possible_attributes}
</possible_attributes>

The attributes may not be explicitly labeled in the email. You will need to identify them based on the context and content of the email. The extracted attributes are provided below:
<extracted_attributes>
{extracted_attributes}
</extracted_attributes>

In order to process the email we must have all the required attributes.
If all the required attributes are present respond with a positive email confirming their meter reading has been noted in our database.
If some of the required attributes are missing respond with a negative email confirming their meter reading has not been updated in our database and ask them to confirm the missing attributes.

Respond to the email as a British Gas customer service agent only using the data in the email to respond. Let the user know the best place to contact us for complaints is Live Chat is the quickest and easiest way to get through, where you can find us Monday to Friday, 8am to 8pm Saturday 9am to 5pm. www.britishgas.co.uk/live_chat

You should write the email using the below guidelines
<guidelines>
{instructions}
</guidelines>

<customer_email>
Hi I would like to update my meter reading for electricity 2099 for 3rd August 2022. Account No.AXXXXXX

Mr Edward Cullen
</customer_email>
Output:
Dear Mr Edward Cullen,

Thank you for providing your meter reading of 2099 on 3rd August 2022 for Account No. AXXXXXX. I can confirm that we have successfully updated your meter reading in our database.

We appreciate you taking the time to submit your actual meter reading, which helps ensure accurate billing. Your next bill will reflect this updated meter reading.

Please let us know if you have any other queries or concerns.

Best regards,
[Your Name]
British Gas Customer Service
</example>

<example>
<customer_email>
Hi I would like to update my meter reading for electricity 2099. Account No.AXXXXXX

Mr Edward Cullen
</customer_email>
Output:
Dear Mr Edward Cullen,

Thank you for providing your meter reading of 2099 for Account No. AXXXXXX. Can you please confirm the date this reading was taken, so that we can update your meter reading in our database.

Just to let you know, it's really easy to use our other channels to submit your meter readings. You can submit your meter readings via:
                    Your Online Account
                    British Gas Energy App
                    Meter Read Telephone Line: 0330 054 5340
                If you need to chat to us in the meantime, the quickest and easiest way to get through is on live chat, where you can find us Monday to Friday, 8am to 8pm Saturday 9am to 5pm.Chat to us

Please let us know if you have any other queries or concerns.

Best regards,
[Your Name]
British Gas Customer Service
</example>

<customer_email>
{customer_email}
</customer_email>
Output:
Here is the response email:"""

    elif "Bill Request" in email_type:
        PROMPT = ""

    elif "Make Payment" in email_type:
        PROMPT = ""

    elif "Complaints" in email_type:
        PROMPT = """You are an expert AI assistant in generating responses to customers for British Gas related to complaints.
I want you to respond to this customer email using only the data in the email or any images the email may contain.

Respond to the email as a British Gas customer service agent only using the data in the email to respond. Let the user know the best place to contact us for complaints is Live Chat is the quickest and easiest way to get through, where you can find us Monday to Friday, 8am to 8pm Saturday 9am to 5pm. www.britishgas.co.uk/live_chat

You should write the email using the below guidelines
<guidelines>
{instructions}
</guidelines>
\n\nAssistant:
Here is the response email:"""

    elif "Switch Home" in email_type:
        PROMPT = """You are an expert AI assistant in generating responses to customers for British Gas related to a home move. 
The email will contain attributes about the customer's home move details.

There are required attributes and possible attributes that may be present in the email:

Required Attributes:
<required_attributes>
{required_attributes}
</required_attributes>

Possible Attributes:
<possible_attributes>
{possible_attributes}
</possible_attributes>

The attributes may not be explicitly labeled in the email. You will need to identify them based on the context and content of the email. The extracted attributes are provided below:
<extracted_attributes>
{extracted_attributes}
</extracted_attributes>

Here are the instructions for how to respond:
1. If the Moving Out Date or Moving In Date in the extracted attributes is after the date the email date or the Moving Out Date is in the future:
Ask the customer to initiate the home move process after they have moved into their new address. Inform them that it is quicker to go through the move-in journey on their online account at https://www.britishgas.co.uk/identity/

2. If all the required attributes have a non null value in the extracted attributes:
Respond with a positive confirmation that their home move details have been noted in the database.

3. If the Moving In Meter Reading attribute is null  or the Moving out Meter Reading attribute is null from the extracted attributes:
Respond asking the customer to confirm consent to set up their account with estimated meter readings. Inform them that it is quicker to go through the move-in journey on their online account at https://www.britishgas.co.uk/identity/

4. If any of the other required attributes (Moving Out Date, Moving In Date, Moving Out Address, Moving In Address) are null in the extracted attributes:
Respond with a negative confirmation that their home move details could not be updated in the database. Ask them to provide the missing required attributes. Inform them that it is quicker to go through the move-in journey on their online account at https://www.britishgas.co.uk/identity/

When writing the email response, follow the guidelines provided below:
<guidelines>
{instructions}
</guidelines>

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
Thank you for contacting British Gas regarding your upcoming home move on 29/05/2024. I understand you have provided your final meter readings of 2221 for gas and 12354 for electricity at your current address of 21 Nevermore Road, SW3 4ST.

Although you have provided all the required details, as your move has not happened yet, we will not be able to process your home move now and encourage you to contact us again after vacating the property.

We appreciate you being a valued British Gas customer. Please feel free to reach out if you have any other queries or concerns regarding your home move or new energy supply. We are here to assist you and ensure a smooth transition.

Thank you again for choosing British Gas. We wish you all the best in your new home!

Sincerely, [Your name] British Gas Customer Service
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
Thank you for contacting British Gas regarding your upcoming home move on 29/05/2024. I understand you have provided your final meter readings of 2221 for gas and 12354 for electricity at your current address of 21 Nevermore Road, SW3 4ST.

Unfortunately you have not provided your new address or the initial meter reads at your new location, so I cannot complete your address switch. It is actually quicker to go through the move-in journey on your online account at https://www.britishgas.co.uk/identity/

We appreciate you being a valued British Gas customer. Please feel free to reach out if you have any other queries or concerns regarding your home move or new energy supply. We are here to assist you and ensure a smooth transition.

Thank you again for choosing British Gas. We wish you all the best in your new home!

Sincerely, [Your name] British Gas Customer Service
</example>

<customer_email>
{customer_email}
</customer_email>
Output:
Here is the response email:"""

    elif "Moving Out" in email_type:
        PROMPT = """You are an expert AI assistant in generating responses to customers for British Gas related to a home move request.
The email content and any extracted attributes will be provided.

There are required attributes and possible attributes that may be present in the email:

Required Attributes:
<required_attributes>
{required_attributes}
</required_attributes>

Possible Attributes:
<possible_attributes>
{possible_attributes}
</possible_attributes>

The attributes may not be explicitly labeled in the email. You will need to identify them based on the context and content of the email. The extracted attributes are provided below:
<extracted_attributes>
{extracted_attributes}
</extracted_attributes>

Once you have reviewed the email content and any extracted attributes, follow these instructions for responding:
1. If the Moving Date in the extracted attributes is after the date the email date or the Moving Date is in the future:
Ask the customer to initiate the home move process after they have moved into their new address

2. If all the required attributes (Moving Date, Meter Reading, Address) are present in the extracted attributes:
Respond with a positive email confirming their home move has been noted in our database and their account closed. Let them know their final bill will be issued within 6 weeks, and any credit in the account will be transferred to you within 5 working days after the final bill is issued

3. If the Meter Reading attribute is missing from the extracted attributes:
Respond asking the customer to confirm consent to close their account with estimated meter readings. If they do not consent, ask them to provide the final meter readings.

4. If any of the other required attributes (Moving Date, Address) are missing from the extracted attributes:
Respond with a negative confirmation that their home move details could not be updated in the database

When writing the email response, follow the guidelines provided in the instructions XML tags:
<guidelines>
{instructions}
</guidelines>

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
Thank you for contacting British Gas regarding your upcoming home move on 29/05/2024. I understand you have provided your final meter readings of 2221 for gas and 12354 for electricity at your current address of 21 Nevermore Road, SW3 4ST.

Although you have provided all the required details, as your move has not happened yet, we will not be able to process your home move now and encourage you to contact us again after vacating the property.

We appreciate you being a valued British Gas customer. Please feel free to reach out if you have any other queries or concerns regarding your home move or new energy supply. We are here to assist you and ensure a smooth transition.

Thank you again for choosing British Gas. We wish you all the best in your new home!

Sincerely, [Your name] British Gas Customer Service
</example>

<customer_email>
{customer_email}
</customer_email>
Output:
Here is the response email:"""

    elif "Moving In" in email_type:
        PROMPT = """You are an AI assistant tasked with generating responses to customer emails for British Gas related to home moves. Here are the steps to follow:

1. Read the provided customer email.
2. Identify the attributes present in the email based on the following list:

Required Attributes:
<required_attributes>
{required_attributes}
</required_attributes>

Possible Attributes:
<possible_attributes>
{possible_attributes}
</possible_attributes>

The attributes may not be labeled explicitly in the email. You will need to infer them from the content.
<extracted_attributes>
{extracted_attributes}
</extracted_attributes>

3. Respond to the email based on the following conditions:
If the Moving Date is after the Email Date or the Moving Date is in the future, ask the customer to initiate the home move after they have moved in.

If all the required attributes (Moving Date, Meter Reading, Address) are present, respond with a positive email confirming their home move has been noted and encourage them to set up a direct debit at www.britishgas.co.uk/set_up_dd.

If the Meter Reading attribute is not present, respond asking the customer to confirm consent to set up with estimated reads.

If the Meter Reading attribute is not present and they do not consent to estimated reads, ask them to reply when they have their first meter reads.

If any of the required attributes are missing, respond with a negative email stating their home move has not been updated and ask them to provide the missing information.

4. Write the response email following the guidelines provided below:
<guidelines>
{instructions}
</guidelines>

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
Thank you for contacting British Gas regarding your upcoming home move on 29/05/2024. I understand you have provided your final meter readings of 2221 for gas and 12354 for electricity at your current address of 21 Nevermore Road, SW3 4ST.

Although you have provided all the required details, as your move has not happened yet, we will not be able to process your home move now and encourage you to contact us again after vacating the property.

We appreciate you being a valued British Gas customer. Please feel free to reach out if you have any other queries or concerns regarding your home move or new energy supply. We are here to assist you and ensure a smooth transition.

Thank you again for choosing British Gas. We wish you all the best in your new home!

Sincerely, [Your name] British Gas Customer Service
</example>

<customer_email>
{customer_email}
</customer_email>
Output:
Here is the response email:"""

    else:
        PROMPT = """You are an expert AI assistant in generating responses to customers for British Gas related to email.
I want you to respond to this customer email using only the data in the email or any images the email may contain.

Respond to the email as a British Gas customer service agent only using the data in the email to respond. Let the user know the best place to contact us for this query is Live Chat is the quickest and easiest way to get through, where you can find us Monday to Friday, 8am to 8pm Saturday 9am to 5pm. www.britishgas.co.uk/live_chat
You should write the email using the below guidelines

<guidelines>
{instructions}
</guidelines>

<customer_email>
{customer_email}
</customer_email>
Output:
Here is the response email:"""

    return PromptTemplate(
        template=PROMPT,
        input_variables=[
            "customer_email",
            "extracted_attributes",
            "instructions",
            "required_attributes",
            "possible_attributes",
        ],
    )
