import base64
import os

readings = {
    "gas_meter_1.jpg": "22627.336",
    "gas_meter_2.jpeg": "00005.901",
    "gas_meter_3.jpeg": "0122",
    "gas_meter_4.jpg": "26140.56",
    "electricity_meter_4.jpeg": "00025",
}


def get_base64_encoded_image(image_path):
    with open(image_path, "rb") as image_file:
        binary_data = image_file.read()
        base_64_encoded_data = base64.b64encode(binary_data)
        return base_64_encoded_data.decode("utf-8")


def get_image_bytes(image_path):
    with open(image_path, "rb") as image_file:
        return bytearray(image_file.read())


def create_query_message_content(query_images, final_message):
    media_types = []
    for query_image in query_images:
        image_media_type = "image/jpeg"
        _, extension = os.path.splitext(query_image)
        if extension.lower() == ".png":
            image_media_type = "image/png"
        elif extension.lower() == ".gif":
            image_media_type = "image/gif"
        elif extension.lower() == ".bmp":
            image_media_type = "image/bmp"
        media_types.append(image_media_type)
    if len(query_images) > 1:
        query_content = []
        for i, query_image in enumerate(query_images):
            query_content.append(
                {
                    "type": "text",
                    "text": f"Image {chr(65+i)}:",
                }
            )
            query_content.append(
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": media_types[i],
                        "data": get_base64_encoded_image(query_image),
                    },
                }
            )
        query_content.append(
            {
                "type": "text",
                "text": final_message,
            }
        )
    else:
        query_content = [
            {
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": media_types[0],
                    "data": get_base64_encoded_image(query_images[0]),
                },
            },
            {
                "type": "text",
                "text": final_message,
            },
        ]
    return query_content


def create_image_read_message_list(
    example_images,
    query_images,
    file_names,
):
    if len(query_images) > 1:
        final_message = "What is the meter reading across these images? what is the meter type?"
    else:
        final_message = "What is the meter reading? what is the meter type?"
    query_content = create_query_message_content(query_images, final_message)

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
                    "text": "What is the meter reading? what is the meter type?",
                },
            ],
        },
        {
            "role": "assistant",
            "content": [
                {
                    "type": "text",
                    "text": f"The meter reading is {readings[file_names[0]]}. The meter type is digital.",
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
                    "text": "What is the meter reading? what is the meter type?",
                },
            ],
        },
        {
            "role": "assistant",
            "content": [
                {
                    "type": "text",
                    "text": f"The meter reading is {readings[file_names[1]]}. The meter type is digital.",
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
                    "text": "What is the meter reading? what is the meter type?",
                },
            ],
        },
        {
            "role": "assistant",
            "content": [
                {
                    "type": "text",
                    "text": f"The meter reading is {readings[file_names[2]]}. The meter type is analog.",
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
                    "text": "What is the meter reading? what is the meter type?",
                },
            ],
        },
        {
            "role": "assistant",
            "content": [
                {
                    "type": "text",
                    "text": f"The meter reading is {readings[file_names[3]]}. The meter type is digital.",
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
                    "text": "What is the meter reading? what is the meter type?",
                },
            ],
        },
        {
            "role": "assistant",
            "content": [
                {
                    "type": "text",
                    "text": f"The meter reading is {readings[file_names[4]]}. The meter type is digital.",
                }
            ],
        },
        {"role": "user", "content": query_content},
    ]


def create_image_validation_message_list(
    query_image,
    image_reading,
):
    final_message = f"Is the meter reading in the image approximately {str(image_reading)}? answer with <answer>YES</answer> or <answer>NO</answer>, do not say anything else."
    query_content = create_query_message_content([query_image], final_message)

    return [{"role": "user", "content": query_content}]
