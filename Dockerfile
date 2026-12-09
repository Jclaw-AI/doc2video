FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg fonts-noto-cjk \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY pyproject.toml README.en.md LICENSE NOTICE ./
COPY doc2video doc2video
RUN pip install --no-cache-dir ".[web]"

RUN useradd --create-home app && mkdir -p /data && chown app /data
USER app
VOLUME ["/data"]
EXPOSE 7860

CMD ["doc2video", "serve", "--host", "0.0.0.0", "--port", "7860", "--data", "/data"]
