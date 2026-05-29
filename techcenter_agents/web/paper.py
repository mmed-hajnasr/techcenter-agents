"""Paper endpoint – extract title and resume from a research paper PDF URL."""

import io
from typing import Literal

import httpx
from fastapi import APIRouter
from pypdf import PdfReader
from pydantic import BaseModel, HttpUrl
from pydantic_ai.exceptions import UsageLimitExceeded

from techcenter_agents.agents.llm_model import Deps
from techcenter_agents.agents.paper_agent import PaperExtraction, extract_paper_info
from techcenter_agents.tracing import get_logger, set_span_attributes, trace_span

router = APIRouter()
logger = get_logger(__name__)

_DEFAULT_TOKEN_LIMIT = 4000
_MAX_PDF_PAGES = 10
"""Read at most this many pages to avoid sending huge documents to the LLM."""


class PaperRequest(BaseModel):
    """Request payload for the paper extraction endpoint."""

    pdf_url: HttpUrl
    tokens_limit: int = _DEFAULT_TOKEN_LIMIT


class SuccessResponse(BaseModel):
    """Successful paper extraction response."""

    type: Literal["paper"]
    payload: PaperExtraction
    tokens_used: int


class ErrorResponse(BaseModel):
    """Error response."""

    type: Literal["error"]
    message: str
    tokens_used: int


def _extract_text_from_pdf(content: bytes) -> str:
    """Extract plain text from raw PDF bytes, limited to the first pages.

    Args:
        content: Raw PDF file bytes.

    Returns:
        Extracted text string.
    """
    reader = PdfReader(io.BytesIO(content))
    pages = reader.pages[:_MAX_PDF_PAGES]
    return "\n".join(page.extract_text() or "" for page in pages)


@router.post("/paper")
@trace_span("paper extraction endpoint")
async def paper_endpoint(
    request: PaperRequest,
) -> SuccessResponse | ErrorResponse:
    """Extract the title and resume from a research paper PDF.

    Fetches the PDF at *pdf_url*, converts it to text (first
    10 pages max), and uses an AI agent to extract the paper title
    and a concise 100-200 word summary.
    """
    pdf_url = str(request.pdf_url)
    set_span_attributes(
        pdf_url=pdf_url,
        tokens_limit=request.tokens_limit,
    )

    # Download PDF
    try:
        async with httpx.AsyncClient(follow_redirects=True, timeout=30) as client:
            response = await client.get(pdf_url)
            response.raise_for_status()
    except httpx.HTTPError as e:
        logger.warn("Failed to fetch PDF", url=pdf_url, error=str(e))
        return ErrorResponse(
            type="error",
            message=f"Could not download PDF: {e}",
            tokens_used=0,
        )

    # Extract text
    try:
        paper_text = _extract_text_from_pdf(response.content)
    except Exception as e:
        logger.warn("Failed to parse PDF", url=pdf_url, error=str(e))
        return ErrorResponse(
            type="error",
            message=f"Could not parse PDF content: {e}",
            tokens_used=0,
        )

    if not paper_text.strip():
        return ErrorResponse(
            type="error",
            message="No readable text found in the PDF (may be scanned/image-based).",
            tokens_used=0,
        )

    deps = Deps(step=1)

    try:
        extraction, tokens_used = await extract_paper_info(
            paper_text,
            deps,
            request.tokens_limit,
        )

        return SuccessResponse(
            type="paper",
            payload=extraction,
            tokens_used=tokens_used,
        )

    except UsageLimitExceeded:
        return ErrorResponse(
            type="error",
            message="Token limit exceeded. Try increasing tokens_limit.",
            tokens_used=request.tokens_limit,
        )
    except Exception as e:
        logger.error("Unexpected error in paper endpoint", error=str(e))
        raise
