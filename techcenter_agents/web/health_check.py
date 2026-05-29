"""Health check endpoint."""

from fastapi import APIRouter

from techcenter_agents.tracing import get_logger, trace_span

router = APIRouter()
logger = get_logger(__name__)

__all__ = ["router"]


@router.get("/health-check")
@trace_span("health_check")
def health_check() -> None:
    """
    Checks the health of a project.

    It returns 200 if the project is healthy.
    """
    logger.info("health_check_done")
