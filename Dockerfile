# Hugging Face Spaces — Docker SDK for Chainlit
# Chainlit is not a native Gradio/Static Space runtime; Docker is required.
# The app listens on port 7860 (Spaces default).

FROM python:3.11-slim

WORKDIR /app

# Minimal system packages for building some wheels
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Cloud-demo dependency set (Voyage + Qdrant Cloud + Mistral + Chainlit).
# Full local/dev stack remains in requirements.txt.
COPY requirements-space.txt .
RUN pip install --no-cache-dir -r requirements-space.txt

COPY . .

# Non-secret cloud-stack defaults. Secrets MUST come from Space Secrets /
# environment variables at runtime (never bake keys into the image).
ENV PYTHONPATH=/app \
    PYTHONUNBUFFERED=1 \
    LLM_PROVIDER=mistral \
    EMBEDDING_PROVIDER=voyage \
    RERANKER_PROVIDER=voyage \
    RETRIEVAL_MODE=dense \
    QDRANT_COLLECTION_NAME=sec_10k_filings_voyage_finance_2 \
    MISTRAL_MODEL=ministral-14b-latest \
    CHAINLIT_HOST=0.0.0.0 \
    PORT=7860

EXPOSE 7860

# Spaces expects the HTTP service on 0.0.0.0:7860
CMD ["chainlit", "run", "app.py", "--host", "0.0.0.0", "--port", "7860", "--headless"]
