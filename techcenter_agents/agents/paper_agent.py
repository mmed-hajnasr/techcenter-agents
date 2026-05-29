"""Agent for extracting resume and title from a research paper PDF."""

from pydantic import BaseModel
from pydantic_ai import Agent
from pydantic_ai.usage import UsageLimits

from techcenter_agents.agents.llm_model import Deps, small_model
from techcenter_agents.tracing import trace_span

PAPER_EXTRACTION_SYSTEM_PROMPT = """\
You are an expert at analyzing academic research papers. Given the text content \
extracted from a research paper PDF, identify and extract two things:

1. The title of the research paper (exactly as it appears in the paper).
2. A concise resume (abstract/summary) of the paper in 100-200 words that captures \
   the main problem addressed, methodology used, key findings, and contributions.

If the title cannot be clearly identified, infer it from the content.
If the paper already contains an abstract, use it as the basis for the resume \
but rephrase it for clarity if needed.

Return ONLY a JSON object matching the required output schema.
All text fields in your response MUST be written in French.
"""

_MAX_TEXT_CHARS = 6000
"""Maximum characters of PDF text sent to the LLM to avoid token overload."""


class PaperExtraction(BaseModel):
    """Extracted information from a research paper."""

    title: str
    """Title of the research paper."""

    resume: str
    """Concise summary of the paper (100-200 words)."""


paper_agent: Agent[Deps, PaperExtraction] = Agent(
    model=small_model,
    output_type=PaperExtraction,
    deps_type=Deps,
    system_prompt=PAPER_EXTRACTION_SYSTEM_PROMPT,
    model_settings={"temperature": 0.2, "top_p": 1},
    instrument=True,
)


@trace_span("Extracting paper title and resume")
async def extract_paper_info(
    paper_text: str,
    deps: Deps,
    token_limit: int,
) -> tuple[PaperExtraction, int]:
    """Extract the title and resume from research paper text.

    Args:
        paper_text: Text content extracted from the PDF (already truncated).
        deps: Agent dependencies.
        token_limit: Maximum tokens allowed for this run.

    Returns:
        Tuple of (PaperExtraction, total_tokens_used).
    """
    truncated = paper_text[:_MAX_TEXT_CHARS]
    result = await paper_agent.run(
        truncated,
        deps=deps,
        usage_limits=UsageLimits(total_tokens_limit=token_limit),
    )
    return result.output, result.usage().total_tokens
