from fastapi import FastAPI
from fastapi.responses import UJSONResponse
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

from techcenter_agents.web import health_check
from techcenter_agents.web.bio import router as bio_router
from techcenter_agents.web.lifespan import lifespan_setup
from techcenter_agents.web.news import router as news_router
from techcenter_agents.web.paper import router as paper_router


def get_app() -> FastAPI:
    """
    Get FastAPI application.

    This is the main constructor of an application.

    :return: application.
    """
    app = FastAPI(
        title="techcenter_agents",
        lifespan=lifespan_setup,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        default_response_class=UJSONResponse,
    )

    # Main router for the API.
    app.include_router(router=health_check.router)
    app.include_router(router=bio_router)
    app.include_router(router=news_router)
    app.include_router(router=paper_router)

    # Instrument FastAPI for OpenTelemetry distributed tracing
    # This enables automatic extraction of trace context from incoming HTTP headers
    # and creates spans for all HTTP requests
    FastAPIInstrumentor.instrument_app(app)

    return app
