FROM --platform=linux/amd64 public.ecr.aws/lambda/python:3.11

ARG REQUIREMENTS_CODE
ARG FUNCTION_CODE

COPY ${REQUIREMENTS_CODE}/requirements.txt ${LAMBDA_TASK_ROOT}

RUN python -m pip install --upgrade pip
RUN python -m pip install -r requirements.txt

COPY lambda/generate_email/generate_emails.py lambda/generate_email/Prompter.py lambda/generate_email/image_prompt.py lambda/generate_email/system_check.py ${LAMBDA_TASK_ROOT}
COPY layers/adosea/python ${LAMBDA_TASK_ROOT}

CMD [ "generate_emails.lambda_handler" ]