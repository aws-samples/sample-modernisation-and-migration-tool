import base64
from typing import Dict


def get_base64_encoded_image(image_path):
    with open(image_path, "rb") as image_file:
        binary_data = image_file.read()
        base_64_encoded_data = base64.b64encode(binary_data)
        return base_64_encoded_data.decode("utf-8")


def create_message_list(
    encoded_images,
    example_image,
    file_names,
    readings: Dict = {
        "gas_meter_1.jpg": "22627.336",
        "gas_meter_2.jpeg": "00005.901",
        "gas_meter_3.jpeg": "0122",
        "electricity_meter_4.jpeg": "00025",
    },
):
    return [
        {
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/jpeg",
                        "data": get_base64_encoded_image(encoded_images[0]),
                    },
                },
                {"type": "text", "text": "What is the meter reading?"},
            ],
        },
        {
            "role": "assistant",
            "content": [{"type": "text", "text": f"The meter reading is {readings[file_names[0]]}."}],
        },
        {
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/jpeg",
                        "data": get_base64_encoded_image(encoded_images[1]),
                    },
                },
                {"type": "text", "text": "What is the meter reading?"},
            ],
        },
        {
            "role": "assistant",
            "content": [{"type": "text", "text": f"The meter reading is {readings[file_names[1]]}."}],
        },
        {
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/jpeg",
                        "data": get_base64_encoded_image(encoded_images[2]),
                    },
                },
                {"type": "text", "text": "What is the meter reading?"},
            ],
        },
        {
            "role": "assistant",
            "content": [{"type": "text", "text": f"The meter reading is {readings[file_names[2]]}."}],
        },
        {
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/jpeg",
                        "data": get_base64_encoded_image(encoded_images[3]),
                    },
                },
                {"type": "text", "text": "What is the meter reading?"},
            ],
        },
        {
            "role": "assistant",
            "content": [{"type": "text", "text": f"The meter reading is {readings[file_names[3]]}."}],
        },
        {
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/png",
                        "data": get_base64_encoded_image(example_image),
                    },
                },
                {"type": "text", "text": "What is the meter reading?"},
            ],
        },
    ]


def create_few_shot_string(
    images: [],
    file_names: [],
    readings: Dict = {
        "gas_meter_1.jpg": "22627.336",
        "gas_meter_2.jpeg": "00005.901",
        "gas_meter_3.jpeg": "0122",
        "electricity_meter_4.jpeg": "00025",
    },
) -> str:
    """
    Create a few shot string for LLM to read meter image

    Returns
    -------
    str
        few shot string
    """
    return f"""Human:
You are an expert AI assistant that can read meter readings from images. Below are examples of what a meter reading output should look like from an image. Using these examples for each image return a meter reading.
If there are multiple meter readings, provide them as a dictionary in this format: "image_name1": ["Meter reading is value1", "image_name2": "Meter reading is value2", "image_name3": "Meter reading is value3"].
If there are no meter readings, return an empty dictionary.
<example 1>
<image> {images[0]} </image>

<output> Meter reading is {readings[file_names[0]]} </output>
"""
