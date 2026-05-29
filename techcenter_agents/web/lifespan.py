from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from techcenter_agents.agents.langfuse_config import init_langfuse
from techcenter_agents.tracing import configure_structlog, init_tracing


@asynccontextmanager
async def lifespan_setup(app: FastAPI) -> AsyncGenerator[None]:
    """
    Actions to run on application startup.

    :param app: the fastAPI application.
    :return: function that actually performs actions.
    """
    app.middleware_stack = None

    # Initialize OpenTelemetry tracing with Jaeger
    init_tracing()

    # Configure structlog for structured logging
    configure_structlog()

    # Initialize Langfuse for agent tracing
    init_langfuse()

    app.middleware_stack = app.build_middleware_stack()

    yield
