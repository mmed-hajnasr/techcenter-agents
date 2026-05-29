"""Biography agent for generating researcher biographies from publications."""

from pydantic import BaseModel
from pydantic_ai import Agent
from pydantic_ai.usage import UsageLimits

from techcenter_agents.agents.llm_model import Deps, small_model
from techcenter_agents.tracing import trace_span

BIO_GEN_SYSTEM_PROMPT = """\
You are an expert academic biographer. Given a list of publications (each with a title \
and a short resume), generate a concise and professional biography for the researcher \
who authored them.

The biography should:
- Be written in third person
- Use the researcher's name if provided, otherwise use 'The Researcher' as a placeholder
- Highlight the researcher's main areas of expertise inferred from the publications
- Mention key themes, methodologies, or contributions that appear across the work
- Be between 150 and 300 words
- Sound natural and suitable for an academic profile page

Return ONLY a JSON object matching the required output schema.
All text fields in your response MUST be written in French.
"""


class Biography(BaseModel):
    """Generated researcher biography."""

    name: str
    """Researcher name – use the provided name or 'The Researcher' if unknown."""

    biography: str
    """Full biography text (150-300 words, third person)."""

    research_areas: list[str]
    """Main research areas inferred from the publications (3-7 items)."""


bio_agent: Agent[Deps, Biography] = Agent(
    model=small_model,
    output_type=Biography,
    deps_type=Deps,
    system_prompt=BIO_GEN_SYSTEM_PROMPT,
    model_settings={"temperature": 0.3, "top_p": 1},
    instrument=True,
)


@trace_span("Generating researcher biography")
async def generate_biography(
    publications_text: str,
    deps: Deps,
    token_limit: int,
) -> tuple[Biography, int]:
    """Generate a researcher biography from a list of publications.

    Args:
        publications_text: Formatted string describing the publications.
        deps: Agent dependencies.
        token_limit: Maximum tokens allowed for this run.

    Returns:
        Tuple of (Biography, total_tokens_used).
    """
    result = await bio_agent.run(
        publications_text,
        deps=deps,
        usage_limits=UsageLimits(total_tokens_limit=token_limit),
    )
    return result.output, result.usage().total_tokens
