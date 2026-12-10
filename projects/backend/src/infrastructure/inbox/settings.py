"""Read inbox settings from the backend environment."""
import os
from pathlib import Path

from dotenv import dotenv_values

_ENV_PATH = Path(__file__).resolve().parents[3] / ".env"


def inbox_settings() -> dict[str, str | None]:
    """Read backend settings with environment variables taking precedence."""
    return {**dotenv_values(_ENV_PATH), **os.environ}
