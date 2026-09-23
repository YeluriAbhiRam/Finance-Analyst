"""
chainlit_app.py
===============
Optional local Chainlit UI over the existing Financial RAG pipeline.

Hugging Face Spaces (free Gradio SDK) uses ``app.py`` instead.

Run locally:
    PYTHONPATH=. chainlit run chainlit_app.py --host 127.0.0.1 --port 8000
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import List, Optional

import chainlit as cl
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

logger = logging.getLogger("rag.ui")


def _get_pipeline() -> Optional[RAGPipeline]:
    return cl.user_session.get("pipeline")


@cl.set_starters
async def set_starters() -> List[cl.Starter]:
    """Suggested questions for a quick local smoke test."""
    return [
        cl.Starter(
            label="Boeing 2023 revenue & loss",
            message=(
                "What was Boeing's total consolidated revenue and GAAP net loss "
                "attributable to shareholders in 2023?"
            ),
        ),
        cl.Starter(
            label="NVIDIA FY2024 segments",
            message=(
                "What business segments does NVIDIA report in its fiscal 2024 Form 10-K?"
            ),
        ),
        cl.Starter(
            label="NVIDIA Data Center YoY",
            message=(
                "How did NVIDIA's Data Center revenue change from fiscal 2023 to "
                "fiscal 2024?"
            ),
        ),
        cl.Starter(
            label="Intel RibbonFET / PowerVia",
            message=(
                "What are the two breakthrough transistor and power routing "
                "technologies introduced in Intel's process roadmap?"
            ),
        ),
        cl.Starter(
            label="Unanswerable (2099)",
            message="What was JPMorgan's total assets as of December 31, 2099?",
        ),
    ]


@cl.on_chat_start
async def on_chat_start() -> None:
    """Greet the user and initialise one RAGPipeline per chat session."""
    await cl.Message(
        content=(
            "# Financial Intelligence RAG\n\n"
            "Ask questions about the financial filings.\n\n"
            "Answers are grounded in retrieved SEC 10-K passages "
            "(Boeing, Intel, JPMorgan, NVIDIA)."
        )
    ).send()

    async with cl.Step(name="Initialising retrieval stack", type="run") as step:
        try:
            validate_cloud_runtime_env()
            pipeline = RAGPipeline()
            # Eagerly connect to Qdrant / Voyage so the first question is faster.
            pipeline._get_retriever()
            cl.user_session.set("pipeline", pipeline)
            step.output = "Ready"
        except Exception as exc:
            logger.exception("Failed to initialise RAGPipeline")
            step.output = f"Failed: {exc}"
            await cl.Message(
                content=(
                    "**Startup error**\n\n"
                    f"Could not initialise the RAG pipeline:\n\n"
                    f"```\n{type(exc).__name__}: {exc}\n```\n\n"
                    "For Hugging Face Spaces, set **Space Secrets** "
                    "`QDRANT_URL`, `QDRANT_API_KEY`, `VOYAGE_API_KEY`, and "
                    "`MISTRAL_AI_STUDIO_KEY` (alias: `MISTRAL_API_KEY`). "
                    "Locally, put the same values in `.env`. See README.md."
                )
            ).send()


@cl.on_message
async def on_message(message: cl.Message) -> None:
    """Run the existing pipeline once and render answer + sources."""
    question = (message.content or "").strip()
    if not question:
        await cl.Message(content="Please enter a financial question.").send()
        return

    pipeline = _get_pipeline()
    if pipeline is None:
        await cl.Message(
            content=(
                "The RAG pipeline is not ready. Refresh the chat to retry "
                "initialisation."
            )
        ).send()
        return

    thinking = cl.Message(content="")
    await thinking.send()

    try:
        async with cl.Step(name="Retrieve → rerank → generate", type="run") as step:
            result = await pipeline.aask(question)
            step.output = (
                f"{result.metadata.total_latency_seconds:.2f}s total · "
                f"{result.metadata.retrieved_count} chunks · "
                f"{'sufficient' if result.metadata.evidence_sufficient else 'insufficient'} evidence"
            )
        thinking.content = format_pipeline_response(result)
        await thinking.update()
    except Exception as exc:
        logger.exception("Pipeline failed for question=%r", question[:120])
        thinking.content = (
            f"**Pipeline error**\n\n`{type(exc).__name__}: {exc}`\n\n"
            "No answer was generated. Please try again or rephrase the question."
        )
        await thinking.update()


@cl.on_chat_end
async def on_chat_end() -> None:
    """Release per-session retriever resources."""
    pipeline = _get_pipeline()
    if pipeline is not None:
        try:
            pipeline.close()
        except Exception as exc:
            logger.debug("Pipeline close skipped: %s", exc)
        cl.user_session.set("pipeline", None)
