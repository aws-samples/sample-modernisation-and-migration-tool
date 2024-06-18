import base64
import os

import cv2

meter_types = {
    "gas_meter_1.jpg": "ANALOG",
    "gas_meter_2.jpeg": "ANALOG",
    "gas_meter_3.jpeg": "DIALS",
    "gas_meter_4.jpg": "DIGITAL",
    "gas_meter_5.png": "ANALOG",
    "electricity_meter_4.jpeg": "DIGITAL",
}

digital_readings_list = {
    "digital_meter_1.jpeg": ["92383.23", "26140.56", "00022", "88and 2", "00025"],
    "digital_meter_2.jpg": ["92383.23", "26140.56", "0122", "88and 2", "08181m3"],
    "digital_meter_3.jpg": ["00000.135", "92383.23", "26140.56", "0122", "88and 2", "08181m3"],
}

correct_digital_readings = {
    "digital_meter_1.jpeg": "00025",
    "digital_meter_2.jpg": "26140.56",
    "digital_meter_3.jpg": "00000.135",
}

analog_readings = {
    "analog_meter_1.jpg": "22627.336",
    "analog_meter_2.jpeg": "00005.901",
    "analog_meter_3.jpg": "10747.220",
}

dials_readings = {
    "dial_meter_1.jpeg": "0122",
    "dial_meter_2.jpeg": "7241",
    "dial_meter_3.png": "15649",
}

DIALS_SYSTEM_PROMPT = """You are an expert in reading dials meters.

A gas dial meter has 4 or more dials, while an electricity dial meter has 5 or more dials.
Each dial turns to point to a number between 0 and 9.
Each dial on their meter will turn in the opposite direction to the ones next to it.
Some dial meters start with a clockwise dial and some start with an anticlockwise dial - check the direction of their dials before you read them.
To read the meter:
Read the first dials from left to right - ignore the large dials or red dials or dials marked 1/10.
If the pointer is between two numbers, write down the lower number - if it's between 9 and 0, write down 9.

If it's a gas dial meter - and the pointer is directly over a number, write down that number.

If it's an electricity dial meter - and the pointer is directly over a number, write down that number and underline it.
If you've underlined a number, check the next dial to the right. If the pointer on that dial is between 9 and 0, reduce the number you've underlined by 1. For example, if you originally wrote down 5, change it to 4.
"""


def get_base64_encoded_image(image_path):
    with open(image_path, "rb") as image_file:
        binary_data = image_file.read()
        base_64_encoded_data = base64.b64encode(binary_data)
        return base_64_encoded_data.decode("utf-8")


def adjust_contrast_brightness(img, contrast: float = 1.0, brightness: int = 0):
    """
    Adjusts contrast and brightness of an uint8 image.
    contrast:   (0.0,  inf) with 1.0 leaving the contrast as is
    brightness: [-255, 255] with 0 leaving the brightness as is
    """
    brightness += int(round(255 * (1 - contrast) / 2))
    return cv2.addWeighted(img, contrast, img, 0, brightness)


def image_to_bts(frame):
    """
    :param frame: WxHx3 ndarray
    """
    _, bts = cv2.imencode(".jpg", frame)
    return bts.tobytes()


def get_image_bytes(image_path):
    img = cv2.imread(image_path)
    img = adjust_contrast_brightness(img, contrast=1.5)
    return image_to_bts(img)
    # with open(image_path, "rb") as image_file:
    #     return bytearray(image_file.read())


def create_meter_type_classification_message_list(
    example_images,
    query_image,
    file_names,
):
    query_message = 'What is the meter type in the image? Is it a meter for electricity or gas? Return your answer within <meter_type>meter type</meter_type><measures>Electricity or Gas</measures>. Meter types can be one of: "DIGITAL" or "ANALOG" or "DIALS". Do not say anything else.'
    query_content = create_query_message_content(query_image, query_message)

    return [
        {
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/jpeg",
                        "data": get_base64_encoded_image(example_images[0]),
                    },
                },
                {
                    "type": "text",
                    "text": 'What is the meter type in the image? Is it a meter for electricity or gas? Return your answer within <meter_type>meter type</meter_type><measures>Electricity or Gas</measures>. Meter types can be one of: "DIGITAL" or "ANALOG" or "DIALS". Do not say anything else.',
                },
            ],
        },
        {
            "role": "assistant",
            "content": [
                {
                    "type": "text",
                    "text": f"<meter_type>{meter_types[file_names[0]]}</meter_type><measures>Gas</measures>",
                }
            ],
        },
        {
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/jpeg",
                        "data": get_base64_encoded_image(example_images[1]),
                    },
                },
                {
                    "type": "text",
                    "text": 'What is the meter type in the image? Is it a meter for electricity or gas? Return your answer within <meter_type>meter type</meter_type><measures>Electricity or Gas</measures>. Meter types can be one of: "DIGITAL" or "ANALOG" or "DIALS". Do not say anything else.',
                },
            ],
        },
        {
            "role": "assistant",
            "content": [
                {
                    "type": "text",
                    "text": f"<meter_type>{meter_types[file_names[1]]}</meter_type><measures>Gas</measures>",
                }
            ],
        },
        {
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/jpeg",
                        "data": get_base64_encoded_image(example_images[2]),
                    },
                },
                {
                    "type": "text",
                    "text": 'What is the meter type in the image? Is it a meter for electricity or gas? Return your answer within <meter_type>meter type</meter_type><measures>Electricity or Gas</measures>. Meter types can be one of: "DIGITAL" or "ANALOG" or "DIALS". Do not say anything else.',
                },
            ],
        },
        {
            "role": "assistant",
            "content": [
                {
                    "type": "text",
                    "text": f"<meter_type>{meter_types[file_names[2]]}</meter_type><measures>Gas</measures>",
                }
            ],
        },
        {
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/jpeg",
                        "data": get_base64_encoded_image(example_images[3]),
                    },
                },
                {
                    "type": "text",
                    "text": 'What is the meter type in the image? Is it a meter for electricity or gas? Return your answer within <meter_type>meter type</meter_type><measures>Electricity or Gas</measures>. Meter types can be one of: "DIGITAL" or "ANALOG" or "DIALS". Do not say anything else.',
                },
            ],
        },
        {
            "role": "assistant",
            "content": [
                {
                    "type": "text",
                    "text": f"<meter_type>{meter_types[file_names[3]]}</meter_type><measures>Gas</measures>",
                }
            ],
        },
        {
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/jpeg",
                        "data": get_base64_encoded_image(example_images[4]),
                    },
                },
                {
                    "type": "text",
                    "text": 'What is the meter type in the image? Is it a meter for electricity or gas? Return your answer within <meter_type>meter type</meter_type><measures>Electricity or Gas</measures>. Meter types can be one of: "DIGITAL" or "ANALOG" or "DIALS". Do not say anything else.',
                },
            ],
        },
        {
            "role": "assistant",
            "content": [
                {
                    "type": "text",
                    "text": f"<meter_type>{meter_types[file_names[4]]}</meter_type><measures>Electricity</measures>",
                }
            ],
        },
        {
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/jpeg",
                        "data": get_base64_encoded_image(example_images[5]),
                    },
                },
                {
                    "type": "text",
                    "text": 'What is the meter type in the image? Is it a meter for electricity or gas? Return your answer within <meter_type>meter type</meter_type><measures>Electricity or Gas</measures>. Meter types can be one of: "DIGITAL" or "ANALOG" or "DIALS". Do not say anything else.',
                },
            ],
        },
        {
            "role": "assistant",
            "content": [
                {
                    "type": "text",
                    "text": f"<meter_type>{meter_types[file_names[5]]}</meter_type><measures>Electricity</measures>",
                }
            ],
        },
        {"role": "user", "content": query_content},
    ]


def create_query_message_content(query_image, final_message):
    image_media_type = "image/jpeg"
    _, extension = os.path.splitext(query_image)
    if extension.lower() == ".png":
        image_media_type = "image/png"
    elif extension.lower() == ".gif":
        image_media_type = "image/gif"
    elif extension.lower() == ".bmp":
        image_media_type = "image/bmp"
    return [
        {
            "type": "image",
            "source": {
                "type": "base64",
                "media_type": image_media_type,
                "data": get_base64_encoded_image(query_image),
            },
        },
        {
            "type": "text",
            "text": final_message,
        },
    ]


def create_analog_image_read_message_list(
    example_images,
    query_image,
    file_names,
):
    final_message = "What is the meter reading in the image? Return the answer within <reading>meter reading</reading>. Do not say anything else."
    query_content = create_query_message_content(query_image, final_message)

    return [
        {
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/jpeg",
                        "data": get_base64_encoded_image(example_images[0]),
                    },
                },
                {
                    "type": "text",
                    "text": "What is the meter reading in the image? Return the answer within <reading>meter reading</reading>. Do not say anything else.",
                },
            ],
        },
        {
            "role": "assistant",
            "content": [
                {
                    "type": "text",
                    "text": f"<reading>{analog_readings[file_names[0]]}</reading>",
                }
            ],
        },
        {
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/jpeg",
                        "data": get_base64_encoded_image(example_images[1]),
                    },
                },
                {
                    "type": "text",
                    "text": "What is the meter reading in the image? Return the answer within <reading>meter reading</reading>. Do not say anything else.",
                },
            ],
        },
        {
            "role": "assistant",
            "content": [
                {
                    "type": "text",
                    "text": f"<reading>{analog_readings[file_names[1]]}</reading>",
                }
            ],
        },
        {
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/jpeg",
                        "data": get_base64_encoded_image(example_images[2]),
                    },
                },
                {
                    "type": "text",
                    "text": "What is the meter reading in the image? Return the answer within <reading>meter reading</reading>. Do not say anything else.",
                },
            ],
        },
        {
            "role": "assistant",
            "content": [
                {
                    "type": "text",
                    "text": f"<reading>{analog_readings[file_names[2]]}</reading>",
                }
            ],
        },
        {"role": "user", "content": query_content},
    ]


def create_digital_image_number_classification_message_list(
    example_images,
    query_image,
    file_names,
    image_numbers,
):
    final_message = f"What is the correct meter reading in the image? choose one of the following values {str(image_numbers)}. Only return the chosen value in this format <value>meter reading</value>. If you cannot make a clear meter reading, respond with <value>None</value>"
    query_content = create_query_message_content(query_image, final_message)

    return [
        {
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/jpeg",
                        "data": get_base64_encoded_image(example_images[0]),
                    },
                },
                {
                    "type": "text",
                    "text": f"What is the correct meter reading in the image? choose one of the following values {str(digital_readings_list[file_names[0]])}. Only return the chosen value in this format <value>meter reading</value>. If you cannot make a clear meter reading, respond with <value>None</value>",
                },
            ],
        },
        {
            "role": "assistant",
            "content": [
                {
                    "type": "text",
                    "text": f"<value>{correct_digital_readings[file_names[0]]}</value>",
                }
            ],
        },
        {
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/jpeg",
                        "data": get_base64_encoded_image(example_images[1]),
                    },
                },
                {
                    "type": "text",
                    "text": f"What is the correct meter reading in the image? choose one of the following values {str(digital_readings_list[file_names[1]])}. Only return the chosen value in this format <value>meter reading</value>. If you cannot make a clear meter reading, respond with <value>None</value>",
                },
            ],
        },
        {
            "role": "assistant",
            "content": [
                {
                    "type": "text",
                    "text": f"<value>{correct_digital_readings[file_names[1]]}</value>",
                }
            ],
        },
        {
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/jpeg",
                        "data": get_base64_encoded_image(example_images[2]),
                    },
                },
                {
                    "type": "text",
                    "text": f"What is the correct meter reading in the image? choose one of the following values {str(digital_readings_list[file_names[2]])}. Only return the chosen value in this format <value>meter reading</value>. If you cannot make a clear meter reading, respond with <value>None</value>",
                },
            ],
        },
        {
            "role": "assistant",
            "content": [
                {
                    "type": "text",
                    "text": f"<value>{correct_digital_readings[file_names[2]]}</value>",
                }
            ],
        },
        {"role": "user", "content": query_content},
    ]


def create_dials_image_read_message_list(
    example_images,
    query_image,
    file_names,
):
    final_message = (
        DIALS_SYSTEM_PROMPT
        + "What is the meter reading in the image? Return the answer within <reading>meter reading</reading>. Do not say anything else."
    )
    query_content = create_query_message_content(query_image, final_message)

    return [
        {
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/jpeg",
                        "data": get_base64_encoded_image(example_images[0]),
                    },
                },
                {
                    "type": "text",
                    "text": "What is the meter reading in the image? Return the answer within <reading>meter reading</reading>. Do not say anything else.",
                },
            ],
        },
        {
            "role": "assistant",
            "content": [
                {
                    "type": "text",
                    "text": f"<reading>{dials_readings[file_names[0]]}</reading>",
                }
            ],
        },
        {
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/jpeg",
                        "data": get_base64_encoded_image(example_images[1]),
                    },
                },
                {
                    "type": "text",
                    "text": DIALS_SYSTEM_PROMPT
                    + "What is the meter reading in the image? Return the answer within <reading>meter reading</reading>. Do not say anything else.",
                },
            ],
        },
        {
            "role": "assistant",
            "content": [
                {
                    "type": "text",
                    "text": f"<reading>{dials_readings[file_names[1]]}</reading>",
                }
            ],
        },
        {
            "role": "user",
            "content": [
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/jpeg",
                        "data": get_base64_encoded_image(example_images[2]),
                    },
                },
                {
                    "type": "text",
                    "text": DIALS_SYSTEM_PROMPT
                    + "What is the meter reading in the image? Return the answer within <reading>meter reading</reading>. Do not say anything else.",
                },
            ],
        },
        {
            "role": "assistant",
            "content": [
                {
                    "type": "text",
                    "text": f"<reading>{dials_readings[file_names[2]]}</reading>",
                }
            ],
        },
        {"role": "user", "content": query_content},
    ]
