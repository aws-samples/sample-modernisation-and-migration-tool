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

meter_types = {
    "gas_meter_1.jpg": "ANALOG",
    "gas_meter_2.jpeg": "ANALOG",
    "gas_meter_3.jpeg": "DIALS",
    "gas_meter_4.jpg": "DIGITAL",
    "electricity_meter_4.jpeg": "DIGITAL",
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


def create_image_read_message_list(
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
                    "text": f"<reading>{readings[file_names[0]]}</reading>",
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
                    "text": f"<reading>{readings[file_names[1]]}</reading>",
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
                    "text": f"<reading>{readings[file_names[2]]}</reading>",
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
                    "text": "What is the meter reading in the image? Return the answer within <reading>meter reading</reading>. Do not say anything else.",
                },
            ],
        },
        {
            "role": "assistant",
            "content": [
                {
                    "type": "text",
                    "text": f"<reading>{readings[file_names[3]]}</reading>",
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
                    "text": "What is the meter reading in the image? Return the answer within <reading>meter reading</reading>. Do not say anything else.",
                },
            ],
        },
        {
            "role": "assistant",
            "content": [
                {
                    "type": "text",
                    "text": f"<reading>{readings[file_names[4]]}</reading>",
                }
            ],
        },
        {"role": "user", "content": query_content},
    ]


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
        {"role": "user", "content": query_content},
    ]


def create_image_number_classification_message_list(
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
