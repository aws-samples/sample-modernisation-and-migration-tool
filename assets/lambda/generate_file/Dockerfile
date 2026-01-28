FROM --platform=linux/amd64 public.ecr.aws/lambda/python:3.12

ARG REQUIREMENTS_CODE
ARG FUNCTION_CODE

COPY ${REQUIREMENTS_CODE}/requirements.txt ${LAMBDA_TASK_ROOT}

RUN dnf update -y && dnf install -y gcc gcc-c++ make

RUN python -m pip install --upgrade pip setuptools wheel
RUN python -m pip install -r requirements.txt

COPY lambda/generate_file ${LAMBDA_TASK_ROOT}
COPY layers/adosea/python ${LAMBDA_TASK_ROOT}

CMD [ "generate_file.lambda_handler" ]