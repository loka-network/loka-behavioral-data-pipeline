FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    WORKBENCH_HOST=0.0.0.0 \
    WORKBENCH_PORT=8000 \
    DATASETS_ROOT=/data/datasets \
    RUNS_ROOT=/data/runs

WORKDIR /app

COPY src/ /app/src/
COPY docs/ /app/docs/
COPY README.md /app/README.md

RUN mkdir -p /data/datasets /data/runs

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
  CMD python3 -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"

CMD ["python3", "-m", "src.cli", "serve"]
