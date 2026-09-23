# Optional Docker packaging (Docker Spaces are paid on current HF plans).
# Free public demo uses Gradio SDK + app.py + requirements-space.txt.
# Listens on port 7860.

FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements-space.txt .
RUN pip install --no-cache-dir -r requirements-space.txt

COPY . .

ENV PYTHONPATH=/app \
    PYTHONUNBUFFERED=1 \
    LLM_PROVIDER=mistral \
    EMBEDDING_PROVIDER=voyage \
    RERANKER_PROVIDER=voyage \
    RETRIEVAL_MODE=dense \
    QDRANT_COLLECTION_NAME=sec_10k_filings_voyage_finance_2 \
    MISTRAL_MODEL=ministral-14b-latest \
    PORT=7860

EXPOSE 7860

CMD ["python", "app.py"]
