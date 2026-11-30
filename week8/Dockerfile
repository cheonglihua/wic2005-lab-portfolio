FROM python:3.12

RUN pip install --no-cache-dir pyang==2.7.1 PyYAML requests \
    && apt-get update \
    && apt-get install -y --no-install-recommends libyang3-tools \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /lab
