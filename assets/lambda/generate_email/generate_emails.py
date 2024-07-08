#########################
#   LIBRARIES & LOGGER
#########################

import json
import logging
import os
import re
import shutil
import sys
import time
from datetime import datetime
from typing import Any, Dict

import boto3
import docx2txt
import nltk
from aws_lambda_powertools.utilities.data_classes import event_source
from aws_lambda_powertools.utilities.typing import LambdaContext
from aws_lambda_powertools.utilities.validation import validator
from botocore.config import Config
from category_constants.system_check import read_from_system
from image_prompt import (
    create_analog_image_read_message_list,
    create_dials_image_read_message_list,
    create_digital_image_number_classification_message_list,
    create_meter_type_classification_message_list,
    get_image_bytes,
)
from langchain.chains import LLMChain
from langchain_community.chat_models import BedrockChat as Bedrock
from messaging.publishers.websocket import WebSocketPublisher
from messaging.service import MessageDeliveryService
from model.bedrock import create_bedrock_client, parse_response, verify_bedrock_client
from model.params import Action, BedrockParams, ModelSpecificParams, load_model_params
from model.parser import CustomJsonDecoder, parse_email_type, parse_json_string, parse_response_string
from PIL import ImageFile
from prompter import (
    classify_email_prompt,
    create_email_generation_prompt,
    extract_attributes_prompt,
)

# from model.streaming import BedrockStreamingCallback
from utils.parsing import APIGatewayProxyEventV2WS
from utils.validation import INPUT_EVENT_VALIDATION_SCHEMA

# from utils.exceptions import CustomCatchValueError

LOGGER = logging.Logger("Email-Generation", level=logging.DEBUG)
HANDLER = logging.StreamHandler(sys.stdout)
HANDLER.setFormatter(logging.Formatter("%(levelname)s | %(name)s | %(message)s"))
LOGGER.addHandler(HANDLER)
S3_BUCKET = os.environ["BUCKET_NAME"]
S3_CLIENT = boto3.client("s3")
S3 = boto3.resource("s3")
NLTK_DATA = "/tmp/nltk_data"
ImageFile.LOAD_TRUNCATED_IMAGES = True

nltk.download("punkt", download_dir=NLTK_DATA)
nltk.download("averaged_perceptron_tagger", download_dir=NLTK_DATA)

#########################
#         PARAMS
#########################

BEDROCK_ROLE_ARN = os.environ["BEDROCK_ROLE_ARN"]
BEDROCK_REGION = os.environ["BEDROCK_REGION"]
BEDROCK_CONFIG = Config(connect_timeout=60, read_timeout=300, retries={"max_attempts": 10})
dynamodb = boto3.resource("dynamodb")
POSSIBLE_ATTRIBUTES_TABLE = dynamodb.Table(os.environ["POSSIBLE_ATTRIBUTES_TABLE_NAME"])
REQUIRED_ATTRIBUTES_TABLE = dynamodb.Table(os.environ["REQUIRED_ATTRIBUTES_TABLE_NAME"])
RESPONSE_INSTRUCTIONS_TABLE = dynamodb.Table(os.environ["RESPONSE_INSTRUCTIONS_TABLE_NAME"])
FEW_SHOT_TABLE = dynamodb.Table(os.environ["FEW_SHOT_TABLE_NAME"])
GUIDELINES_TABLE = dynamodb.Table(os.environ["GUIDELINES_TABLE_NAME"])

# path where we cache json response data
account_id = boto3.client("sts").get_caller_identity()["Account"]
stack_name = "centrica-emails"
cache_bucket = f"{stack_name.lower()}-data-{account_id}"
cache_prefix = "cached_data/llm_response_cache"
input_prefix = "inputs"


#########################
#         CLIENTS
#########################

BEDROCK_CLIENT, EXPIRATION = create_bedrock_client(BEDROCK_ROLE_ARN, BEDROCK_REGION, BEDROCK_CONFIG)

TEXTRACT_CLIENT = boto3.client("textract", region_name=BEDROCK_REGION)

#########################
#        HANDLER
#########################

image_readings_per_file = {}
image_readings_gas_or_electric_per_file = {}


def convert_types(d):
    quarterdateformat = "%Y-%m-%d"
    for k, v in d.items():
        new_v = v
        if isinstance(v, str):
            # match for float
            if re.match(r"(-?\d+\.?\d*)", v):
                try:
                    if "." in v:
                        new_v = float(v)
                    else:
                        new_v = int(v)
                except:
                    new_v = v

            # match for date
            if re.match(r"([12]\d{3}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01]))", v):
                new_v = datetime.strptime(v, quarterdateformat).date()

        d[k] = new_v
    return d


def extract_floats(text):
    return [float(x) for x in re.findall(r"(-?\d+\.?\d*)", text)]


def has_numbers(text):
    return any(char.isdigit() for char in text)


def surround_float_with_quotes(text):
    return re.sub(r"(-?\d+\.?\d*)", r'"\1"', text)


def handle_digital_meter(
    image,
    few_shot_images,
    few_shot_filenames,
    model_id,
    body,
):
    # send to Textract
    img_numbers = []
    image_bytes = get_image_bytes(image)
    # Call Amazon Textract
    response = TEXTRACT_CLIENT.detect_document_text(Document={"Bytes": image_bytes})

    # detected text
    for item in response["Blocks"]:
        if item["BlockType"] == "LINE" and has_numbers(item["Text"]):
            img_numbers.append(item["Text"])
    LOGGER.info(f"Numeric outputs from Textract {img_numbers}")
    message_list = create_digital_image_number_classification_message_list(
        example_images=few_shot_images,
        file_names=few_shot_filenames,
        query_image=image,
        image_numbers=img_numbers,
    )
    response = BEDROCK_CLIENT.invoke_model(
        modelId=model_id,
        body=json.dumps(
            {
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": body["model_params"]["output_length"],
                "messages": message_list,
            }
        ),
    )
    result = json.loads(response.get("body").read())
    reading = parse_response(result.get("content", [])[0]["text"], tag="value")
    LOGGER.info(f"LLM answer for image reading in digital meter: {reading}")
    return reading


def handle_analog_meter(
    image,
    few_shot_images,
    few_shot_filenames,
    model_id,
    body,
):
    # read the meter value with LLM
    message_list = create_analog_image_read_message_list(
        example_images=few_shot_images,
        file_names=few_shot_filenames,
        query_image=image,
    )
    response = BEDROCK_CLIENT.invoke_model(
        modelId=model_id,
        body=json.dumps(
            {
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": body["model_params"]["output_length"],
                "messages": message_list,
            }
        ),
    )
    result = json.loads(response.get("body").read())
    reading = parse_response(result.get("content", [])[0]["text"], tag="reading")
    LOGGER.info(f"LLM answer for image reading in analog meter: {reading}")
    return reading


def handle_dials_meter(
    image,
    few_shot_images,
    few_shot_filenames,
    model_id,
    body,
):
    # read the meter value with LLM
    message_list = create_dials_image_read_message_list(
        example_images=few_shot_images,
        file_names=few_shot_filenames,
        query_image=image,
    )
    response = BEDROCK_CLIENT.invoke_model(
        modelId=model_id,
        body=json.dumps(
            {
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": body["model_params"]["output_length"],
                "messages": message_list,
            }
        ),
    )
    result = json.loads(response.get("body").read())
    reading = parse_response(result.get("content", [])[0]["text"], tag="reading")
    LOGGER.info(f"LLM answer for image reading in dials meter: {reading}")
    return reading


def _lambda_handler(
    event: APIGatewayProxyEventV2WS,
    context: LambdaContext,
    message_service: MessageDeliveryService,
) -> Dict[str, Any]:
    """
    Lambda handler
    """

    ### PREPARATIONS

    # counters
    time.time()

    # parse event
    try:
        # Event source: API Gateway
        body = event.json_body
    except TypeError:
        # Event source: Direct invocation
        #  -> Direct invocation body is already deserialized
        #  -> Access to event.json_body raises a TypeError
        body = event.body
    LOGGER.info(f"Received body: {body}")

    customer_email = body["customer_email"]
    email = body["email"]
    action = body["action"]  # could be "generate_email" or "read_meters"
    # in case of read meters, the response should be value = st.session_state["meter_images"][filename]

    # get images in email
    doc_file_name = f"Example Emails/{customer_email}.docx"
    local_file_path = f"/tmp/{doc_file_name.split('/', 1)[-1]}"
    img_file_path = "/tmp/img/"
    LOGGER.info(f"Downloading {doc_file_name} from S3 bucket {S3_BUCKET} to {local_file_path}.")
    S3_CLIENT.download_file(S3_BUCKET, doc_file_name, local_file_path)

    if not os.path.exists(img_file_path):
        os.makedirs(img_file_path)

    docx2txt.process(local_file_path, img_file_path)

    img = []
    filenames = []
    for img_file in os.listdir(img_file_path):
        img.append(img_file_path + img_file)
        filenames.append(img_file)

    # get fixed model params
    model_id = body["model_params"]["model_id"]
    fixed_params = load_model_params(
        action=Action.RAG,
        model_id=model_id,
        logger=LOGGER,
    )

    # load variable model params
    model_params = ModelSpecificParams(
        model_id=model_id,
        params=BedrockParams(
            max_tokens=body["model_params"]["output_length"],
            stop_sequences=fixed_params["STOP_WORDS"],
            temperature=body["model_params"]["temperature"],
            top_p=(fixed_params["TOP_P"] if fixed_params.get("TOP_P") is not None else 1),
            top_k=(fixed_params["TOP_K"] if fixed_params.get("TOP_K") is not None else 0),
        ),
    )
    LOGGER.info(f"MODEL_PARAMS: {model_params.to_dict()}")

    # define bedrock client for embedding model and llm later
    global BEDROCK_CLIENT, EXPIRATION
    if not verify_bedrock_client(EXPIRATION):
        LOGGER.info("Bedrock client expired, will refresh token.")
        BEDROCK_CLIENT, EXPIRATION = create_bedrock_client(BEDROCK_ROLE_ARN, BEDROCK_REGION, BEDROCK_CONFIG)

    # set up LLM
    LOGGER.info("Using Bedrock LLM.")
    # LLM with the user-selected model ID
    # streaming_callback = BedrockStreamingCallback(message_service=message_service)
    llm = Bedrock(
        client=BEDROCK_CLIENT,
        model_id=model_id,
        model_kwargs=model_params.to_dict(),
        # streaming=True,
        # callbacks=[streaming_callback],
    )

    if img and doc_file_name not in image_readings_per_file:
        # download few shot images
        meter_type_few_shot_filenames = []
        meter_type_few_shot_images = []
        bucket = S3.Bucket(S3_BUCKET)
        for obj in bucket.objects.filter(Prefix="example_pictures/meter_types/"):
            if not obj.key.endswith("/"):
                local_fs_file_path = f"/tmp/{obj.key.split('/')[-1]}"
                S3_CLIENT.download_file(S3_BUCKET, obj.key, local_fs_file_path)
                LOGGER.info(f"Downloaded {obj.key} to {local_fs_file_path}")
                meter_type_few_shot_images.append(local_fs_file_path)
                meter_type_few_shot_filenames.append(obj.key.split("/")[-1])

        meter_images_reads, meter_gas_or_electric = {}, {}
        for image, filename in zip(img, filenames):
            message_list = create_meter_type_classification_message_list(
                example_images=meter_type_few_shot_images, file_names=meter_type_few_shot_filenames, query_image=image
            )
            response = BEDROCK_CLIENT.invoke_model(
                modelId=model_id,
                body=json.dumps(
                    {
                        "anthropic_version": "bedrock-2023-05-31",
                        "max_tokens": body["model_params"]["output_length"],
                        "messages": message_list,
                    }
                ),
            )
            result = json.loads(response.get("body").read())
            meter_type = parse_response(result.get("content", [])[0]["text"], tag="meter_type")
            gas_or_electric = parse_response(result.get("content", [])[0]["text"], tag="measures")
            LOGGER.info(f"Meter type is: {meter_type} and it measures {gas_or_electric}")
            if meter_type == "DIGITAL":
                # download few shot images
                digital_few_shot_filenames = []
                digital_few_shot_images = []
                bucket = S3.Bucket(S3_BUCKET)
                for obj in bucket.objects.filter(Prefix="example_pictures/digital_meters/"):
                    if not obj.key.endswith("/"):
                        local_fs_file_path = f"/tmp/{obj.key.split('/')[-1]}"
                        S3_CLIENT.download_file(S3_BUCKET, obj.key, local_fs_file_path)
                        LOGGER.info(f"Downloaded {obj.key} to {local_fs_file_path}")
                        digital_few_shot_images.append(local_fs_file_path)
                        digital_few_shot_filenames.append(obj.key.split("/")[-1])
                reading = handle_digital_meter(
                    image,
                    digital_few_shot_images,
                    digital_few_shot_filenames,
                    model_id,
                    body,
                )
            elif meter_type == "DIALS":
                # download few shot images
                dials_few_shot_filenames = []
                dials_few_shot_images = []
                bucket = S3.Bucket(S3_BUCKET)
                for obj in bucket.objects.filter(Prefix="example_pictures/dials_meters/"):
                    if not obj.key.endswith("/"):
                        local_fs_file_path = f"/tmp/{obj.key.split('/')[-1]}"
                        S3_CLIENT.download_file(S3_BUCKET, obj.key, local_fs_file_path)
                        LOGGER.info(f"Downloaded {obj.key} to {local_fs_file_path}")
                        dials_few_shot_images.append(local_fs_file_path)
                        dials_few_shot_filenames.append(obj.key.split("/")[-1])
                reading = handle_dials_meter(
                    image,
                    dials_few_shot_images,
                    dials_few_shot_filenames,
                    model_id,
                    body,
                )
            else:  # meter_type == "ANALOG":
                # download few shot images
                analog_few_shot_filenames = []
                analog_few_shot_images = []
                bucket = S3.Bucket(S3_BUCKET)
                for obj in bucket.objects.filter(Prefix="example_pictures/analog_meters/"):
                    if not obj.key.endswith("/"):
                        local_fs_file_path = f"/tmp/{obj.key.split('/')[-1]}"
                        S3_CLIENT.download_file(S3_BUCKET, obj.key, local_fs_file_path)
                        LOGGER.info(f"Downloaded {obj.key} to {local_fs_file_path}")
                        analog_few_shot_images.append(local_fs_file_path)
                        analog_few_shot_filenames.append(obj.key.split("/")[-1])
                reading = handle_analog_meter(
                    image,
                    analog_few_shot_images,
                    analog_few_shot_filenames,
                    model_id,
                    body,
                )
            meter_images_reads[filename] = reading
            meter_gas_or_electric[filename] = gas_or_electric

        image_readings_per_file[doc_file_name] = meter_images_reads
        image_readings_gas_or_electric_per_file[doc_file_name] = meter_gas_or_electric

        LOGGER.info(f"Image reading: {str(meter_images_reads)}, and {str(meter_gas_or_electric)}")

    # clean-up img folder, in order not to create conflicts between files
    folder = img_file_path
    for filename in os.listdir(folder):
        file_path = os.path.join(folder, filename)
        try:
            if os.path.isfile(file_path) or os.path.islink(file_path):
                os.unlink(file_path)
            elif os.path.isdir(file_path):
                shutil.rmtree(file_path)
        except Exception as e:
            print("Failed to delete %s. Reason: %s" % (file_path, e))

    if action == "read_meters":
        # create cropped images from email images for textract
        serialized_response_body = json.dumps(
            {
                "meter_images": json.dumps(image_readings_per_file[doc_file_name]),
                "type": "message",
                "action": "close",
            }
        )
        message_service.post(payload=serialized_response_body)
        return

    image_reading = ""
    if doc_file_name in image_readings_per_file:
        llm_image_readings = image_readings_per_file[doc_file_name]
        gas_or_electrics = image_readings_gas_or_electric_per_file[doc_file_name]
        human_meter_readings = body["human_meter_reads"]
        for image, llm_reading in llm_image_readings.items():
            if image in human_meter_readings and human_meter_readings[image].strip():
                human_reading = human_meter_readings[image]
                reading = human_reading
                image_readings_per_file[doc_file_name][image] = human_reading
            else:
                reading = llm_reading

            gas_or_electric = gas_or_electrics[filename]
            image_reading += f"Meter read for image: {image} is: {reading}, and it measures {gas_or_electric}\n"

    # intermediate message to the UI
    serialized_response_body = json.dumps(
        {
            "answer": "Preparing to start generation...",
            "type": "stream",
        }
    )
    message_service.post(payload=serialized_response_body)

    # classify the initial category of the prompt
    classify_prompt = classify_email_prompt()

    # send to LLM
    llm_chain = LLMChain(llm=llm, prompt=classify_prompt, verbose=True)

    llm_response = llm_chain({"email": email})

    # parse LLM response
    email_type = parse_email_type(parse_response(llm_response["text"], tag="summary"))
    LOGGER.info(f"LLM answer for email_type: {email_type}")

    # get dynamoDB Values
    required_attributes = json.loads(
        REQUIRED_ATTRIBUTES_TABLE.get_item(Key={"category": email_type}, ProjectionExpression="attributes")["Item"][
            "attributes"
        ]
    )
    possible_attributes = json.loads(
        POSSIBLE_ATTRIBUTES_TABLE.get_item(Key={"category": email_type}, ProjectionExpression="attributes")["Item"][
            "attributes"
        ]
    )
    response_instructions = RESPONSE_INSTRUCTIONS_TABLE.get_item(
        Key={"category": email_type}, ProjectionExpression="instructions"
    )["Item"]["instructions"]
    few_shot_examples = FEW_SHOT_TABLE.get_item(Key={"category": email_type}, ProjectionExpression="examples")["Item"][
        "examples"
    ]
    guidelines = GUIDELINES_TABLE.get_item(Key={"category": email_type}, ProjectionExpression="guidelines")["Item"][
        "guidelines"
    ]


    LOGGER.info(f"required_attributes: {required_attributes}")
    LOGGER.info(f"possible_attributes: {possible_attributes}")
    LOGGER.info(f"response_instructions: {response_instructions}")
    LOGGER.info(f"few_shot_examples: {few_shot_examples}")
    LOGGER.info(f"guidelines: {guidelines}")

    # extract attributes prompt
    attributes_prompt = extract_attributes_prompt()
    llm_chain = LLMChain(llm=llm, prompt=attributes_prompt, verbose=True)
    attributes = []
    counter = 1
    for k, v in required_attributes.items():
        attributes.append(f"{counter}. {k}: {v}")
        counter += 1
    for k, v in possible_attributes.items():
        attributes.append(f"{counter}. {k}: {v}")
        counter += 1

    llm_response_att = llm_chain(
        {
            "email": email,
            "image_readings": f"The meter reading is {image_reading}",
            "attributes": "\n".join(attributes),
        }
    )
    LOGGER.info(f"LLM answer for attributes: {llm_response_att}")

    # extracted attributes
    json_dec = CustomJsonDecoder()
    extracted_att_dict = json_dec.decode(parse_json_string(llm_response_att["text"]))
    LOGGER.info(f"Extracted attributes: {extracted_att_dict}")

    # complete system checks
    system_check_dict = read_from_system(
        extracted_attributes=extracted_att_dict,
        email_type=email_type,
    )

    # define email generation prompt using the email_type
    email_prompt = create_email_generation_prompt(email_type=email_type)
    # send to LLM
    llm_chain = LLMChain(llm=llm, prompt=email_prompt, verbose=True)
    llm_response = llm_chain(
        {
            "customer_email": email,
            "email_type": email_type,
            "extracted_attributes": json.dumps(system_check_dict, default=str),
            "instructions": guidelines,
            "required_attributes": required_attributes,  # json.dumps(REQUIRED_ATTRIBUTES_DICT[email_type]),
            "possible_attributes": possible_attributes,  # json.dumps(POSSIBLE_ATTRIBUTES_DICT[email_type]),
            "response_instructions": response_instructions,  # RESPONSE_INSTRUCTIONS_DICT[email_type],
            "few_shot_examples": few_shot_examples,  # FEW_SHOT_EXAMPLE_DICT[email_type],
        }
    )

    LOGGER.info(f"Generation llm call output: {llm_response}")
    # parse generated email response
    email_llm_answer = parse_response_string(llm_response["text"])
    LOGGER.info(f"Generated email: {email_llm_answer}")

    # response
    serialized_response_body = json.dumps(
        {
            "llm_email": email_llm_answer,
            "type": "message",
            "action": "close",
        }
    )
    message_service.post(payload=serialized_response_body)


@validator(inbound_schema=INPUT_EVENT_VALIDATION_SCHEMA)
@event_source(data_class=APIGatewayProxyEventV2WS)
def lambda_handler(event: APIGatewayProxyEventV2WS, context: LambdaContext) -> Dict[str, Any]:
    message_service = MessageDeliveryService()
    try:
        # Event source: API Gateway
        connection_id = event.request_context.connection_id
        if connection_id:
            LOGGER.info("Received WebSocket request: enabling WebSocket support")
            endpoint_url = f"https://{event.request_context.domain_name}/{event.request_context.stage}"
            message_service.attach(WebSocketPublisher(endpoint_url=endpoint_url, connection_id=connection_id))
    except KeyError:
        # Event source: Direct invocation
        #   -> Payloads are assumed not to feature a request_context field
        #   -> Access to connection_id raises a KeyError
        LOGGER.info("Received request from direct invocation")
    return _lambda_handler(event=event, context=context, message_service=message_service)
