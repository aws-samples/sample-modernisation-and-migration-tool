FROM --platform=linux/amd64 public.ecr.aws/lambda/python:3.11

ARG REQUIREMENTS_CODE
ARG FUNCTION_CODE

COPY ${REQUIREMENTS_CODE}/requirements.txt ${LAMBDA_TASK_ROOT}

RUN yum update -y
#used to get rid of Error ImportError: libGL.so.1: cannot open shared object file: No such file or directory
#RUN yum install mesa-libGL -y
#RUN yum install libglvnd-glx -y
#RUN yum install gcc openssl-devel wget tar - y

RUN python -m pip install --upgrade pip
RUN python -m pip install -r requirements.txt

COPY lambda/run_similarity ${LAMBDA_TASK_ROOT}
COPY layers/adosea/python ${LAMBDA_TASK_ROOT}

CMD [ "run_similarity.lambda_handler" ]