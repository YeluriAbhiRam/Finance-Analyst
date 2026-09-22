---
title: Financial Intelligence RAG
emoji: 📈
colorFrom: blue
colorTo: green
sdk: docker
app_port: 7860
pinned: false
short_description: SEC 10-K RAG with Voyage, Qdrant Cloud, and Mistral
---

# Financial Intelligence RAG

Grounded question answering over SEC 10-K filings (Boeing, Intel, JPMorgan, NVIDIA).

**Pipeline:** query → dense retrieval (Voyage + Qdrant Cloud) → Voyage rerank → Mistral generation → answer + sources

**UI:** Chainlit (`app.py`) — thin presentation layer over `src.pipeline.RAGPipeline`.

Canonical retrieval/evidence baseline (50 golden queries): avg source recall **0.867**, precision **0.660**, numeric recall **0.723**, strict passes **34/50**. See `results/baseline.md`.

## Local development

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt          # full local/dev stack
# or, for the same lean cloud set used on Spaces:
# pip install -r requirements-space.txt

cp .env.example .env                     # fill secrets locally — never commit .env

PYTHONPATH=. chainlit run app.py --host 127.0.0.1 --port 8000
```

CLI (no UI):

```bash
PYTHONPATH=. python scripts/ask.py "What was Boeing revenue in 2023?"
```

---

## Hugging Face Spaces deployment

Chainlit is **not** a Gradio/Static Space SDK. The supported path for this app is a **Docker** Space on **CPU Basic** (all model calls are remote APIs).

### Required Space type / runtime

| Setting | Value |
|---|---|
| Space SDK | **Docker** |
| Hardware | **CPU basic** (enough; no local GPU models) |
| App port | **7860** (see `Dockerfile` / README frontmatter `app_port`) |
| Startup command | `chainlit run app.py --host 0.0.0.0 --port 7860 --headless` |

### Required secrets (Space Settings → Secrets)

Use the **project’s existing variable names** (do not commit values):

| Secret | Purpose |
|---|---|
| `QDRANT_URL` | Qdrant Cloud cluster URL |
| `QDRANT_API_KEY` | Qdrant Cloud API key |
| `VOYAGE_API_KEY` | Voyage embeddings + reranking |
| `MISTRAL_AI_STUDIO_KEY` | Mistral chat generation |

Aliases accepted by the app (optional): `VOYAGE_AI_KEY`, `MISTRAL_API_KEY`.

### Recommended non-secret Space variables (or Dockerfile defaults)

These are already set as `ENV` in the `Dockerfile`; override in Space **Variables** only if needed:

- `LLM_PROVIDER=mistral`
- `EMBEDDING_PROVIDER=voyage`
- `RERANKER_PROVIDER=voyage`
- `RETRIEVAL_MODE=dense`
- `QDRANT_COLLECTION_NAME=sec_10k_filings_voyage_finance_2`
- `MISTRAL_MODEL=ministral-14b-latest`

### High-level deployment steps

1. Create a new Hugging Face Space with **SDK = Docker** (CPU basic).
2. Push this repository (or the Space-connected git remote) so `Dockerfile`, `app.py`, `requirements-space.txt`, `src/`, `config/`, and `.chainlit/` are present.
3. In **Settings → Variables and secrets**, add the four secrets above.
4. Wait for the Space build; the container runs the Dockerfile `CMD` on port **7860**.
5. Open the Space URL and ask a question (starters are available in the UI).

Do **not** put API keys in `Dockerfile`, `README.md`, or any tracked file.

### Runtime notes

- Vector search uses **Qdrant Cloud** only (`QDRANT_URL` must be set).
- Embeddings and reranking use **Voyage HTTP APIs**.
- Generation uses the **Mistral API** (`ministral-14b-latest` by default).
- No local Qdrant path, BM25 index, or GPU weights are required at runtime when the cloud defaults above are active.
- Missing secrets surface a clear startup error in the Chainlit UI (see `src/runtime_env.py`).
