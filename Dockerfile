# NexRAG requires Python 3.12+.
FROM python:3.12-slim

# build-essential: some dependency wheels. curl: health checks.
RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN chmod +x entrypoint.sh

# 8501 = Streamlit UI, 9464 = NexRAG Prometheus metrics endpoint
EXPOSE 8501 9464

ENTRYPOINT ["./entrypoint.sh"]
