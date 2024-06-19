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
Bill Requests. Select this category if the human question is related to bill copy requests.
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


def create_email_generation_prompt(email_type: str) -> PromptTemplate:
    PROMPT = """<Instructions>You are an AI assistant who is expert in replying to customer service emails. You will be responding to a customer email for British Gas related to a {email_type}. The email will contain attributes about the customer's {email_type} details.

There are required attributes and extracted attributes that may be present in the email or the extracted attributes.
The attributes may not be explicitly labeled in the email. You will need to identify them based on the context and content of the email.
The list of required attributes will be provided in XML tags of required_attributes. The list of extracted attributes will be provided in XML tags of extracted_attributes.
The required attributes MUST be present in order to handle the user request, otherwise the user request cannot be fulfilled.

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
