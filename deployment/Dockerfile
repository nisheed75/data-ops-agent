FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y \
    postgresql-client \
    bash \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Skills travel with the deployment
COPY .agents/ .agents/

HEALTHCHECK --interval=30s --timeout=10s --start-period=60s \
    CMD curl -f http://localhost:8090/health || exit 1

ENV PYTHONPATH=/app/src

CMD ["python", "src/pipeline_monitor.py"]
