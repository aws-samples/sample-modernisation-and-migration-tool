import base64
import os

import cv2
import numpy as np
from PIL import Image

readings = {
    "gas_meter_1.jpg": "22627.336",
    "gas_meter_2.jpeg": "00005.901",
    "gas_meter_3.jpeg": "0122",
    "gas_meter_4.jpg": "26140.56",
    "electricity_meter_4.jpeg": "00025",
}

readings_list = {
    "gas_meter_1.jpg": ["00005.901", "22627.336", "92383.23"],
    "gas_meter_2.jpeg": ["92383.23", "22627.336", "00005.901", "88and 2"],
    "gas_meter_3.jpeg": ["92383.23", "22627.336", "0122", "88and 2", "haha 22"],
    "gas_meter_4.jpg": ["92383.23", "26140.56", "0122", "88and 2", "08181m3"],
    "electricity_meter_4.jpeg": ["92383.23", "26140.56", "00022", "88and 2", "00025"],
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


def create_image_number_classification_message_list(
    example_images,
    query_images,
    file_names,
    image_numbers,
):
    if len(query_images) > 1:
        final_message = f"What is the correct meter reading across these images? choose one of the following values {str(image_numbers)}. Only return the chosen value in this format <value>meter reading</value>. If you cannot make a clear meter reading, respond with <value>None</value>"
    else:
        final_message = f"What is the correct meter reading in the image? choose one of the following values {str(image_numbers)}. Only return the chosen value in this format <value>meter reading</value>. If you cannot make a clear meter reading, respond with <value>None</value>"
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
                    "text": f"What is the correct meter reading in the image? choose one of the following values {str(readings_list[file_names[0]])}. Only return the chosen value in this format <value>meter reading</value>. If you cannot make a clear meter reading, respond with <value>None</value>",
                },
            ],
        },
        {
            "role": "assistant",
            "content": [
                {
                    "type": "text",
                    "text": f"<value>{readings[file_names[0]]}</value>",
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
                    "text": f"What is the correct meter reading in the image? choose one of the following values {str(readings_list[file_names[1]])}. Only return the chosen value in this format <value>meter reading</value>. If you cannot make a clear meter reading, respond with <value>None</value>",
                },
            ],
        },
        {
            "role": "assistant",
            "content": [
                {
                    "type": "text",
                    "text": f"<value>{readings[file_names[1]]}</value>",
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
                    "text": f"What is the correct meter reading in the image? choose one of the following values {str(readings_list[file_names[2]])}. Only return the chosen value in this format <value>meter reading</value>. If you cannot make a clear meter reading, respond with <value>None</value>",
                },
            ],
        },
        {
            "role": "assistant",
            "content": [
                {
                    "type": "text",
                    "text": f"<value>{readings[file_names[2]]}</value>",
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
                    "text": f"What is the correct meter reading in the image? choose one of the following values {str(readings_list[file_names[3]])}. Only return the chosen value in this format <value>meter reading</value>. If you cannot make a clear meter reading, respond with <value>None</value>",
                },
            ],
        },
        {
            "role": "assistant",
            "content": [
                {
                    "type": "text",
                    "text": f"<value>{readings[file_names[3]]}</value>",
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
                    "text": f"What is the correct meter reading in the image? choose one of the following values {str(readings_list[file_names[4]])}. Only return the chosen value in this format <value>meter reading</value>. If you cannot make a clear meter reading, respond with <value>None</value>",
                },
            ],
        },
        {
            "role": "assistant",
            "content": [
                {
                    "type": "text",
                    "text": f"<value>{readings[file_names[4]]}</value>",
                }
            ],
        },
        {"role": "user", "content": query_content},
    ]


def create_image_decimals_message_list(
    example_images,
    file_names,
    query_image,
    image_reading,
):
    final_message = f"Look at the image and the meter reading {str(image_reading)}. Determine if there is a missing decimal point in the reading, and return the corrected value <value>correct reading</value>. If the original reading value was correct, return <value>original meter read</value>"
    query_content = create_query_message_content([query_image], final_message)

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
                    "text": "Look at the image and the meter reading 22627336. Determine if there is a missing decimal point in the reading, and return the corrected value <value>correct reading</value>. If the original reading value was correct, return <value>original meter read</value>",
                },
            ],
        },
        {
            "role": "assistant",
            "content": [
                {
                    "type": "text",
                    "text": f"<value>{readings[file_names[0]]}</value>",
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
                    "text": f"Look at the image and the meter reading {str(readings[file_names[1]])}. Determine if there is a missing decimal point in the reading, and return the corrected value <value>correct reading</value>. If the original reading value was correct, return <value>original meter read</value>",
                },
            ],
        },
        {
            "role": "assistant",
            "content": [
                {
                    "type": "text",
                    "text": f"<value>{readings[file_names[1]]}</value>",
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


def meter_disp_segment(img, cropped_file_path):
    img_num = 0
    for img_path in img:
        imgArr_o = cv2.imread(img_path)

        # Convert the image to grayscale
        gray = cv2.cvtColor(imgArr_o, cv2.COLOR_BGR2GRAY)

        # Apply Gaussian blur to reduce noise
        blur = cv2.GaussianBlur(gray, (5, 5), 0)

        # Apply adaptive thresholding to enhance text regions
        thresh = cv2.adaptiveThreshold(blur, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 11, 2)

        # Find contours in the thresholded image
        contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        # Create a mask to hold the filtered regions
        mask = np.zeros_like(thresh)

        # Loop through the contours
        for cnt in contours:
            # Get the bounding rectangle of the contour
            x, y, w, h = cv2.boundingRect(cnt)

            # Filter contours based on their aspect ratio and area
            if w / h > 0.5 and w * h > 100:
                # Draw the filtered contour on the mask
                cv2.drawContours(mask, [cnt], -1, 255, -1)

        # Apply the mask to the original image
        result = cv2.bitwise_and(imgArr_o, imgArr_o, mask=mask)
        im = Image.fromarray(result)
        im.save(f"{cropped_file_path}/cropped_file_image{img_num}.jpeg")

        img_num += 1
