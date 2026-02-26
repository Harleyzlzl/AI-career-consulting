import time
from typing import Any

from openai import OpenAI

import config


def create_llm_client(api_key: str | None = None) -> OpenAI:
    key = api_key if api_key is not None else config.LLM_API_KEY
    return OpenAI(api_key=key, base_url=config.LLM_BASE_URL, timeout=config.LLM_TIMEOUT_SECONDS)


def chat_completion_with_retry(
    llm_client: OpenAI,
    *,
    model: str,
    messages: list[dict[str, str]],
    temperature: float | None = None,
    max_tokens: int | None = None,
) -> Any:
    last_error: Exception | None = None
    for attempt in range(config.LLM_MAX_RETRIES):
        try:
            kwargs = {"model": model, "messages": messages}
            if temperature is not None:
                kwargs["temperature"] = temperature
            if max_tokens is not None:
                kwargs["max_tokens"] = max_tokens
            return llm_client.chat.completions.create(**kwargs)
        except Exception as exc:
            last_error = exc
            if attempt >= config.LLM_MAX_RETRIES - 1:
                break
            time.sleep(config.LLM_RETRY_BACKOFF_SECONDS * (attempt + 1))
    assert last_error is not None
    raise last_error
