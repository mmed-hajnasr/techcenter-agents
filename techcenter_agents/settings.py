import enum
from pathlib import Path
from tempfile import gettempdir

from pydantic_settings import BaseSettings, SettingsConfigDict

TEMP_DIR = Path(gettempdir())


class LogLevel(enum.StrEnum):
    """Possible log levels."""

    NOTSET = "notset"
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    FATAL = "fatal"


class Settings(BaseSettings):
    """
    Application settings.

    These parameters can be configured
    with environment variables.
    """

    host: str = "127.0.0.1"
    port: int = 8001
    # quantity of workers for uvicorn
    workers_count: int = 1
    # Enable uvicorn reloading
    reload: bool = False

    # Current environment
    environment: str = "dev"

    log_level: LogLevel = LogLevel.INFO

    # Grpc endpoint for opentelemetry.
    # E.G. http://localhost:4317
    opentelemetry_endpoint: str
    rust_endpoint: str

    langfuse_secret_key: str
    langfuse_public_key: str
    langfuse_base_url: str

    # Database Configuration
    database_host: str
    database_name: str
    database_port: int
    database_username: str
    database_password: str
    database_require_ssl: bool

    # External API Keys
    mistral_api_key: str
    openrouter_api_key: str
    google_api_key: str
    groq_api_key: str

    # Pydantic Settings Config

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="AGENTS_",
        env_file_encoding="utf-8",
    )


# NOTE: ignore is ok because the values are provided via environment variables
settings = Settings()  # type: ignore[call-arg]
