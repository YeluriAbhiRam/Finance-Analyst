"""
app.py
======
Gradio UI for Hugging Face Spaces (free Gradio SDK).

Thin presentation layer over ``src.pipeline.RAGPipeline`` — no duplicate
retrieval or LLM logic. Optional local Chainlit demo: ``chainlit_app.py``.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Optional

import gradio as gr
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

load_dotenv(PROJECT_ROOT / ".env")

from src.pipeline import RAGPipeline  # noqa: E402
from src.runtime_env import validate_cloud_runtime_env  # noqa: E402
from src.ui_format import format_pipeline_response  # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
)
for _noisy in ("httpx", "httpcore", "urllib3", "openai", "transformers"):
    logging.getLogger(_noisy).setLevel(logging.WARNING)

logger = logging.getLogger("rag.gradio")

_pipeline: Optional[RAGPipeline] = None
_init_error: Optional[str] = None

EXAMPLE_QUESTIONS = [
    "What business segments does NVIDIA report in its fiscal 2024 Form 10-K?",
    "What was Boeing's total consolidated revenue and GAAP net loss attributable to shareholders in 2023?",
    "How did NVIDIA's Data Center revenue change from fiscal 2023 to fiscal 2024?",
    "What are the two breakthrough transistor and power routing technologies introduced in Intel's process roadmap?",
    "What was JPMorgan's total assets as of December 31, 2099?",
]


def _get_pipeline() -> RAGPipeline:
    """Lazy singleton so Spaces cold-start validates secrets once."""
    global _pipeline, _init_error
    if _pipeline is not None:
        return _pipeline
    if _init_error is not None:
        raise RuntimeError(_init_error)
    try:
        validate_cloud_runtime_env()
        pipeline = RAGPipeline()
        pipeline._get_retriever()
        _pipeline = pipeline
        return _pipeline
    except Exception as exc:
        _init_error = f"{type(exc).__name__}: {exc}"
        logger.exception("Failed to initialise RAGPipeline")
        raise RuntimeError(_init_error) from exc


def answer_question(question: str) -> str:
    """Run retrieve → rerank → generate once and return markdown for the UI."""
    question = (question or "").strip()
    if not question:
        return "Please enter a financial question."
    try:
        pipeline = _get_pipeline()
        result = pipeline.ask(question)
        return format_pipeline_response(result)
    except Exception as exc:
        logger.exception("Pipeline failed for question=%r", question[:120])
        return (
            "**Startup / pipeline error**\n\n"
            f"```\n{type(exc).__name__}: {exc}\n```\n\n"
            "On Hugging Face Spaces, set **Secrets**: `QDRANT_URL`, "
            "`QDRANT_API_KEY`, `VOYAGE_API_KEY`, and `MISTRAL_AI_STUDIO_KEY` "
            "(alias: `MISTRAL_API_KEY`). Locally, use `.env`. See README.md."
        )


def build_demo() -> gr.Blocks:
    with gr.Blocks(title="Financial Intelligence RAG") as demo:
        gr.Markdown(
            """
# Financial Intelligence RAG

Ask questions about the indexed SEC 10-K filings (Boeing, Intel, JPMorgan, NVIDIA).

Answers are grounded in retrieved passages (Voyage + Qdrant Cloud → Mistral).
"""
        )
        question = gr.Textbox(
            label="Question",
            lines=3,
            placeholder="e.g. What was Boeing's consolidated revenue in 2023?",
        )
        ask = gr.Button("Ask", variant="primary")
        output = gr.Markdown(label="Answer")
        gr.Examples(examples=EXAMPLE_QUESTIONS, inputs=question)
        ask.click(fn=answer_question, inputs=question, outputs=output)
        question.submit(fn=answer_question, inputs=question, outputs=output)
    return demo


demo = build_demo()

if __name__ == "__main__":
    demo.queue().launch(server_name="0.0.0.0", server_port=7860)
