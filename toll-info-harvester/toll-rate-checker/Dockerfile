# Stage 1: Build image
FROM mcr.microsoft.com/playwright/python:v1.40.0-jammy as build-image

USER root
# Install build dependencies
RUN apt-get update && \
    apt-get install -y \
    g++ \
    make \
    cmake \
    unzip \
    libcurl4-openssl-dev

# Set function directory
ARG FUNCTION_DIR="/function"
WORKDIR ${FUNCTION_DIR}

# Copy only the necessary files for installing dependencies
COPY requirements-docker.txt ${FUNCTION_DIR}/

# Install the runtime interface client and dependencies
RUN pip3 install --target ${FUNCTION_DIR} awslambdaric && \
    pip3 install --target ${FUNCTION_DIR} boto3 && \
    pip3 install -r ${FUNCTION_DIR}/requirements-docker.txt --target ${FUNCTION_DIR}

# Stage 2: Create the final image
FROM mcr.microsoft.com/playwright/python:v1.40.0-jammy

USER root

ARG FUNCTION_DIR="/function"
WORKDIR ${FUNCTION_DIR}

# Copy only the necessary files from the build image
COPY --from=build-image ${FUNCTION_DIR} ${FUNCTION_DIR}/

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PREFECT_HOME=${FUNCTION_DIR}/.prefect \
    PREFECT__BACKEND="server" \
    # DEBUG=pw:api,pw:browser* \
    HOME=/tmp/ \
    PATH="${FUNCTION_DIR}:$PATH"

# Set other environment variables from build arguments
ARG PREFECT_API_URL
ARG PREFECT_API_KEY
ARG GSHEET_CREDS
ENV PREFECT_API_URL=${PREFECT_API_URL} \
    PREFECT_API_KEY=${PREFECT_API_KEY} \
    PREFECT_FLOW_DEFAULT_RETRIES=0\
    PREFECT_TASK_DEFAULT_RETRIES=0\
    GSHEET_CREDS=${GSHEET_CREDS}

# Additional configuration and entry point
# RUN prefect config set PREFECT_FLOW_DEFAULT_RETRIES=0 && \
#     prefect config set PREFECT_TASK_DEFAULT_RETRIES=0

COPY . ${FUNCTION_DIR}/

ENTRYPOINT [ "sh", "entry_script.sh" ]
CMD ["child_handler/app.child_handler"]
