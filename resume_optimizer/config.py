"""Runtime configuration loaded from environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

from resume_optimizer.exceptions import ConfigurationError

load_dotenv()

ALLOWED_EXTENSIONS = {".pdf", ".docx"}
MAX_FILE_SIZE_BYTES = 8 * 1024 * 1024
MIN_RESUME_CHARS = 80
MIN_JOB_DESCRIPTION_CHARS = 40
MAX_RESUME_CHARS = 40_000
MAX_JOB_DESCRIPTION_CHARS = 20_000


@dataclass(frozen=True)
class Settings:
    openai_api_key: str
    openai_model: str
    request_timeout_seconds: float = 90.0
    max_retries: int = 2


def get_settings(*, require_api_key: bool = True) -> Settings:
    api_key = (os.getenv("OPENAI_API_KEY") or "").strip()
    model = (os.getenv("OPENAI_MODEL") or "gpt-4o").strip() or "gpt-4o"
    if require_api_key and not api_key:
        raise ConfigurationError(
            "OPENAI_API_KEY is not set. Add it to your environment or a local .env file."
        )
    return Settings(openai_api_key=api_key, openai_model=model)
