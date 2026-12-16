# Rose Core — image MVP. Base épinglée par digest ; BASE_IMAGE permet un miroir (même digest).
ARG BASE_IMAGE=python@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7
FROM ${BASE_IMAGE}
RUN apt-get update \
 && apt-get install -y --no-install-recommends ffmpeg libchromaprint-tools \
 && rm -rf /var/lib/apt/lists/* \
 && useradd --system --uid 10001 --home /nonexistent rose
WORKDIR /app
COPY pyproject.toml ./
COPY rose_core ./rose_core
RUN pip install --no-cache-dir . && rm -rf /root/.cache
USER rose
ENV ROSE_INBOX=/inbox ROSE_STORE=/store
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8080/health',timeout=3)"
CMD ["uvicorn", "rose_core.api:create_app", "--factory", "--host", "0.0.0.0", "--port", "8080"]
