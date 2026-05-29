"""News article endpoint – generate a news article from a research publication."""

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel
from pydantic_ai.exceptions import UsageLimitExceeded

from techcenter_agents.agents.llm_model import Deps
from techcenter_agents.agents.news_agent import NewsArticle, Researcher, generate_news_article
from techcenter_agents.tracing import get_logger, set_span_attributes, trace_span

router = APIRouter()
logger = get_logger(__name__)

_DEFAULT_TOKEN_LIMIT = 4000


class NewsArticleRequest(BaseModel):
    """Request payload for the news article endpoint."""

    title: str
    resume: str
    researchers: list[Researcher]
    tokens_limit: int = _DEFAULT_TOKEN_LIMIT


class SuccessResponse(BaseModel):
    """Successful news article response."""

    type: Literal["news_article"]
    payload: NewsArticle
    tokens_used: int


class ErrorResponse(BaseModel):
    """Error response."""

    type: Literal["error"]
    message: str
    tokens_used: int


@router.post("/news-article")
@trace_span("news article endpoint")
async def news_article_endpoint(
    request: NewsArticleRequest,
) -> SuccessResponse | ErrorResponse:
    """Generate a catchy news article from a research publication.

    Given the publication *title*, *resume*, and a list of *researchers*
    (each with a name and short biography), the agent produces a compelling
    headline and a 250-400 word article written for a general audience.
    """
    set_span_attributes(
        publication_title=request.title,
        researchers_count=len(request.researchers),
        tokens_limit=request.tokens_limit,
    )

    researchers_text = "\n\n".join(
        f"Researcher: {r.name}\nBiography: {r.biography}" for r in request.researchers
    )
    prompt_text = (
        f"Publication Title: {request.title}\n\n"
        f"Resume: {request.resume}\n\n"
        f"Researchers:\n{researchers_text}"
    )

    deps = Deps(step=1)

    try:
        article, tokens_used = await generate_news_article(
            prompt_text,
            deps,
            request.tokens_limit,
        )

        return SuccessResponse(
            type="news_article",
            payload=article,
            tokens_used=tokens_used,
        )

    except UsageLimitExceeded:
        return ErrorResponse(
            type="error",
            message="Token limit exceeded. Try increasing tokens_limit or shortening the inputs.",
            tokens_used=request.tokens_limit,
        )
    except Exception as e:
        logger.error("Unexpected error in news article endpoint", error=str(e))
        raise
