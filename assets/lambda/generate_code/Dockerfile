FROM --platform=linux/amd64 public.ecr.aws/lambda/python:3.11

ARG REQUIREMENTS_CODE
ARG FUNCTION_CODE

COPY ${REQUIREMENTS_CODE}/requirements.txt ${LAMBDA_TASK_ROOT}

RUN yum update -y
RUN yum install gcc gcc-c++ -y

RUN python -m pip install --upgrade pip
RUN python -m pip install -r requirements.txt

COPY lambda/generate_code ${LAMBDA_TASK_ROOT}
COPY layers/app/python ${LAMBDA_TASK_ROOT}

CMD [ "generate_code.lambda_handler" ]
