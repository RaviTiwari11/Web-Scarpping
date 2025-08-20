# Use an official Python runtime as a parent image
FROM mcr.microsoft.com/playwright:v1.42.0-focal as build-image

# Set environment variables for Playwright to work correctly
ENV LC_ALL=C.UTF-8
ENV LANG=C.UTF-8

# Set a working directory inside the container
WORKDIR /project

# Copy your Python files into the container
COPY . /project

# Install necessary system dependencies and build tools
RUN apt-get update && apt-get install -y --no-install-recommends \
    libnss3 \
    libx11-xcb1 \
    libxcomposite1 \
    libxcursor1 \
    libxdamage1 \
    libxi6 \
    libxtst6 \
    libnss3 \
    libnspr4 \
    libatk1.0-0 \
    libatk-bridge2.0-0 \
    libxss1 \
    libxkbcommon0 \
    libgtk-3-0 \
    libatspi2.0-0 \
    libpangocairo-1.0-0 \
    libpango-1.0-0 \
    libcairo2 \
    libdbus-glib-1-2 \
    libglib2.0-0 \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/* 
    
# RUN apt install python3
RUN echo "which python"

# RUN apt install python3.9 -y
# RUN python3 -m easy_install install pip
# Install Playwright Python package
RUN apt update\
&& apt install -y software-properties-common\
&& add-apt-repository ppa:deadsnakes/ppa\
&& apt update\
&& apt install -y python3.9

RUN apt update\
&& apt install python3-pip -y


RUN apt update\
&& pip3 install -r requirements.txt

# Run your Python script that uses Playwright
CMD ["python3", "app/main.py"]