from dataclasses import dataclass

from pydantic_ai.models.mistral import MistralModel
from pydantic_ai.providers.mistral import MistralProvider

from techcenter_agents.settings import settings


@dataclass
class Deps:
    """Dependencies for AI agents."""

    step: int


small_model = MistralModel(
    "mistral-small-latest", provider=MistralProvider(api_key=settings.mistral_api_key)
)

medium_model = MistralModel(
    "mistral-medium-latest", provider=MistralProvider(api_key=settings.mistral_api_key)
)
