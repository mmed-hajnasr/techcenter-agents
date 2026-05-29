"""Agent for generating a news article from a research publication."""

from pydantic import BaseModel, field_validator
from pydantic_ai import Agent
from pydantic_ai.usage import UsageLimits
from pydantic_ai.exceptions import ModelRetry

from techcenter_agents.agents.llm_model import Deps, small_model
from techcenter_agents.tracing import trace_span

NEWS_ARTICLE_SYSTEM_PROMPT = """\
You are a talented science journalist writing for a general audience. \
Given a research publication (title, resume) and the researchers who authored it \
(names and short biographies), write an engaging news article that makes the science \
accessible and exciting to non-experts.

Guidelines:
- Write a **headline** that is catchy, intriguing, and avoids jargon – think front page \
  of a popular science magazine. The headline MUST be 5 words or fewer.
- Write the **article** body (250-400 words) in plain, lively language that anyone can \
  understand. Use analogies and real-world impact to explain the research.
- Start with a compelling hook sentence that grabs attention immediately.
- Explain *why* the research matters and what problem it solves.
- Briefly mention the researchers in a human way (e.g., "Dr. Jane Doe, an expert in…").
- End with a forward-looking sentence about potential future impact.
- Avoid bullet points – write flowing prose.
- Do NOT use academic jargon or hedge every claim with "may" / "could" excessively.

Return ONLY a JSON object matching the required output schema.
All text fields in your response MUST be written in French.
"""


class Researcher(BaseModel):
    """A researcher who contributed to the publication."""

    name: str
    biography: str


class NewsArticle(BaseModel):
    """Generated news article about a research publication."""

    headline: str
    """Catchy, jargon-free headline for the article (5 words max)."""

    @field_validator("headline")
    @classmethod
    def validate_headline_length(cls, v: str) -> str:
        """Enforce a maximum of 5 words in the headline."""
        if len(v.split()) > 5:
            raise ModelRetry(f"Headline must be 5 words or fewer, got: '{v}'")
        return v

    article: str
    """Full article body (250-400 words) written for a general audience."""


news_agent: Agent[Deps, NewsArticle] = Agent(
    model=small_model,
    output_type=NewsArticle,
    deps_type=Deps,
    system_prompt=NEWS_ARTICLE_SYSTEM_PROMPT,
    model_settings={"temperature": 0.6, "top_p": 1},
    instrument=True,
)


@trace_span("Generating news article")
async def generate_news_article(
    prompt_text: str,
    deps: Deps,
    token_limit: int,
) -> tuple[NewsArticle, int]:
    """Generate a news article from publication and researcher info.

    Args:
        prompt_text: Formatted string with publication title, resume, and researcher bios.
        deps: Agent dependencies.
        token_limit: Maximum tokens allowed for this run.

    Returns:
        Tuple of (NewsArticle, total_tokens_used).
    """
    result = await news_agent.run(
        prompt_text,
        deps=deps,
        usage_limits=UsageLimits(total_tokens_limit=token_limit),
    )
    return result.output, result.usage().total_tokens
