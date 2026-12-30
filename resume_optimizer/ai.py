"""OpenAI client helpers for structured resume analysis and rewriting."""

from __future__ import annotations

import json
import time
from typing import TypeVar

from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AuthenticationError,
    OpenAI,
    RateLimitError,
)
from pydantic import BaseModel, ValidationError

try:
    from openai import ContentFilterFinishReasonError, LengthFinishReasonError
except ImportError:  # pragma: no cover - older SDKs keep these in an internal module
    try:
        from openai.lib._parsing._completions import (
            ContentFilterFinishReasonError,
            LengthFinishReasonError,
        )
    except ImportError:
        class LengthFinishReasonError(Exception):
            pass

        class ContentFilterFinishReasonError(Exception):
            pass

from resume_optimizer.config import Settings
from resume_optimizer.exceptions import AIResponseError

T = TypeVar("T", bound=BaseModel)


def build_client(settings: Settings) -> OpenAI:
    return OpenAI(api_key=settings.openai_api_key, timeout=settings.request_timeout_seconds)


def parse_structured_response(
    client: OpenAI,
    settings: Settings,
    *,
    system_prompt: str,
    user_prompt: str,
    response_model: type[T],
    temperature: float,
) -> T:
    last_error: Exception | None = None
    attempts = settings.max_retries + 1

    for attempt in range(attempts):
        try:
            completion = client.chat.completions.parse(
                model=settings.openai_model,
                temperature=temperature,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                response_format=response_model,
            )
            message = completion.choices[0].message
            if message.refusal:
                raise AIResponseError(f"The model refused the request: {message.refusal}")
            if message.parsed is None:
                raw = message.content or ""
                return _parse_raw_json(raw, response_model)
            return message.parsed
        except (AuthenticationError,) as exc:
            raise AIResponseError("OpenAI authentication failed. Check OPENAI_API_KEY.") from exc
        except (LengthFinishReasonError, ContentFilterFinishReasonError) as exc:
            last_error = exc
        except (RateLimitError, APITimeoutError, APIConnectionError, APIStatusError) as exc:
            last_error = exc
            if attempt < attempts - 1:
                time.sleep(1.5 * (attempt + 1))
                continue
        except (ValidationError, json.JSONDecodeError, AIResponseError) as exc:
            last_error = exc
            if attempt < attempts - 1:
                time.sleep(0.5)
                continue
        except Exception as exc:  # noqa: BLE001 - surface unexpected provider errors cleanly
            last_error = exc
            if attempt < attempts - 1:
                time.sleep(0.5)
                continue

    raise AIResponseError(_format_ai_error(last_error)) from last_error


def _parse_raw_json(raw: str, response_model: type[T]) -> T:
    if not raw.strip():
        raise AIResponseError("The model returned an empty response.")
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise AIResponseError("The model returned invalid JSON.") from exc
    try:
        return response_model.model_validate(payload)
    except ValidationError as exc:
        raise AIResponseError(f"The model JSON did not match the expected schema: {exc}") from exc


def _format_ai_error(error: Exception | None) -> str:
    if error is None:
        return "OpenAI request failed."
    if isinstance(error, RateLimitError):
        return "OpenAI rate limit reached. Please wait and try again."
    if isinstance(error, APITimeoutError):
        return "The OpenAI request timed out. Please try again."
    if isinstance(error, APIConnectionError):
        return "Could not connect to OpenAI. Check your network and try again."
    if isinstance(error, APIStatusError):
        return f"OpenAI API error ({error.status_code}): {error.message}"
    return f"OpenAI request failed: {error}"
