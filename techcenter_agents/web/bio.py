"""Biography endpoint – generate a researcher biography from a list of publications."""

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel
from pydantic_ai.exceptions import UsageLimitExceeded

from techcenter_agents.agents.bio_agent import Biography, generate_biography
from techcenter_agents.agents.llm_model import Deps
from techcenter_agents.tracing import get_logger, set_span_attributes, trace_span

router = APIRouter()
logger = get_logger(__name__)

_DEFAULT_TOKEN_LIMIT = 4000


class Publication(BaseModel):
    """A single publication entry."""

    title: str
    resume: str


class BiographyRequest(BaseModel):
    """Request payload for the biography endpoint."""

    publications: list[Publication]
    researcher_name: str | None = None
    tokens_limit: int = _DEFAULT_TOKEN_LIMIT


class SuccessResponse(BaseModel):
    """Successful biography response."""

    type: Literal["biography"]
    payload: Biography
    tokens_used: int


class ErrorResponse(BaseModel):
    """Error response."""

    type: Literal["error"]
    message: str
    tokens_used: int


@router.post("/biography")
@trace_span("biography endpoint")
async def biography_endpoint(
    request: BiographyRequest,
) -> SuccessResponse | ErrorResponse:
    """Generate a researcher biography from a list of publications.

    Each publication must have a *title* and a *resume* (short abstract).
    The agent infers the researcher's areas of expertise and produces a
    professional 150-300 word biography in third person.
    """
    set_span_attributes(
        publications_count=len(request.publications),
        tokens_limit=request.tokens_limit,
        researcher_name=request.researcher_name or "unknown",
    )

    # Format publications into a single prompt string
    name_line = f"Researcher name: {request.researcher_name}\n\n" if request.researcher_name else ""
    publications_text = name_line + "\n\n".join(
        f"Publication {i + 1}\nTitle: {pub.title}\nResume: {pub.resume}"
        for i, pub in enumerate(request.publications)
    )

    deps = Deps(step=1)

    try:
        biography, tokens_used = await generate_biography(
            publications_text,
            deps,
            request.tokens_limit,
        )

        return SuccessResponse(
            type="biography",
            payload=biography,
            tokens_used=tokens_used,
        )

    except UsageLimitExceeded:
        return ErrorResponse(
            type="error",
            message="Token limit exceeded. Try increasing tokens_limit or reducing the number of publications.",
            tokens_used=request.tokens_limit,
        )
    except Exception as e:
        logger.error("Unexpected error in biography endpoint", error=str(e))
        raise
