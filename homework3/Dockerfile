# Build from the project root: docker build -f homework3-data-talks/Dockerfile -t <registry>/padel-pulse-hw3:1 .
FROM pytorch/pytorch:2.13.0-cuda13.0-cudnn9-runtime

ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 PIP_BREAK_SYSTEM_PACKAGES=1 HF_HOME=/cache/huggingface
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends espeak-ng && rm -rf /var/lib/apt/lists/*
COPY official-course/01-consistent-media-generation-on-serverless-gpus/code/docker/requirements.txt /app/requirements.txt
RUN pip install -r /app/requirements.txt
RUN mkdir -p /cache /data /assets/fonts
COPY official-course/01-consistent-media-generation-on-serverless-gpus/code/common.py /app/common.py
COPY official-course/01-consistent-media-generation-on-serverless-gpus/code/models.py /app/models.py
COPY official-course/01-consistent-media-generation-on-serverless-gpus/assets/fonts /assets/fonts
COPY homework3-data-talks/worker.py /app/worker.py
ENTRYPOINT ["python", "/app/worker.py"]

