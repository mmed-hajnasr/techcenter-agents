"""Step1 endpoint – kept as reference only.

This file is NOT registered in application.py. It documents the original
multi-step workflow pattern (validate → generate) and is preserved here for
reference when adding more workflow endpoints in the future.
"""


router = APIRouter()
logger = get_logger(__name__)


class UserResponseSimpleText(BaseModel):
    """User response model."""

    project_id: str
    tokens_limit: int
    type: Literal["simple_text"]
    payload: str


class Stup2RegenRequest(BaseModel):
    """Request model for regenerating step2 question."""

    project_id: str
    tokens_limit: int
    user_feedback: str
    type: Literal["multiple_choice"]
    payload: Step2Setup


class SuccessResponse(BaseModel):
    """Successful step1 response."""

    type: Literal["multiple_choice"]
    payload: Step2Setup
    next: bool | None = None
    tokens_used: int


@router.post("/step1")
@trace_span("step1 endpoint")
async def step1_endpoint(
    request: UserResponseSimpleText,
    db_pool: AsyncConnectionPool = Depends(get_db_pool),
) -> SuccessResponse | ErrorResponse:
    """Step1 endpoint to validate and generate feature selection questions."""
    set_span_attributes(
        project_id=request.project_id,
        tokens_limit=request.tokens_limit,
    )

    try:
        async with db_pool.connection() as conn:
            project_fetcher = ProjectDataFetcher(
                connection=conn,
                project_id=request.project_id,
            )
            deps = Deps(project_fetcher=project_fetcher, step=1)

            # First validate the user input
            validation_response, validation_tokens = await validate_step1(
                request.payload,
                deps,
                request.tokens_limit,
            )

            # If validation failed, return error response
            if isinstance(validation_response, ValidationError):
                return ContextError(
                    tokens_used=validation_tokens,
                    error=validation_response.status,
                    message=validation_response.explanation,
                )

            deps.step = 2  # Update step for the next agent

            # Calculate remaining tokens
            remaining_tokens = request.tokens_limit - validation_tokens

            step2_setup, gen_setup_tokens = await gen_step2(
                request.payload,
                deps,
                remaining_tokens,
            )

            total_tokens = validation_tokens + gen_setup_tokens

            return SuccessResponse(
                type="multiple_choice",
                payload=step2_setup,
                next=True,
                tokens_used=total_tokens,
            )

    except UsageLimitExceeded:
        return TokenExceededError(tokens_used=request.tokens_limit)
    except Exception as e:
        raise LoggedHTTPException(e) from e


@router.post("/regenerate_step2")
@trace_span("regenerate_step2 endpoint")
async def regenerate_step2_endpoint(
    request: Stup2RegenRequest,
    db_pool: AsyncConnectionPool = Depends(get_db_pool),
) -> SuccessResponse | ErrorResponse:
    """Regenerate step2 endpoint to regenerate objectives based on user feedback."""
    set_span_attributes(
        project_id=request.project_id,
        tokens_limit=request.tokens_limit,
    )

    try:
        async with db_pool.connection() as conn:
            project_fetcher = ProjectDataFetcher(
                connection=conn,
                project_id=request.project_id,
            )
            deps = Deps(project_fetcher=project_fetcher, step=2)

            step2_setup, gen_setup_tokens = await regen_step2(
                user_feedback=request.user_feedback,
                original_objectives=request.payload.options,
                deps=deps,
                token_limit=request.tokens_limit,
            )

            # If validation failed, return error response
            if isinstance(step2_setup, ValidationError):
                return ContextError(
                    tokens_used=gen_setup_tokens,
                    error=step2_setup.status,
                    message=step2_setup.explanation,
                )

            # keep the same question but update the options based on user feedback
            step2_setup.question = request.payload.question

            return SuccessResponse(
                type="multiple_choice",
                payload=step2_setup,
                next=True,
                tokens_used=gen_setup_tokens,
            )

    except UsageLimitExceeded:
        return TokenExceededError(tokens_limit=request.tokens_limit)
    except Exception as e:
        raise LoggedHTTPException(e) from e
