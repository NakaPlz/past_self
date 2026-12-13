"""Thin client for SubQ Savant (OpenAI-compatible API)."""

from __future__ import annotations

import random
import time
from typing import Optional

from openai import OpenAI

from .config import SUBQ_API_KEY, SUBQ_BASE_URL, SUBQ_MODEL


class SavantError(RuntimeError):
    pass


class Savant:
    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        model: Optional[str] = None,
    ):
        key = api_key or SUBQ_API_KEY
        if not key:
            raise SavantError(
                "SUBQ_API_KEY is not set. Copy .env.example to .env and add your key from console.subq.ai."
            )
        self.client = OpenAI(api_key=key, base_url=base_url or SUBQ_BASE_URL, timeout=900)
        self.model = model or SUBQ_MODEL
        self.last_usage: dict = {}

    def complete(
        self,
        system: str,
        user: str,
        max_tokens: int = 16_000,
        schema: Optional[dict] = None,
        reasoning_effort: Optional[str] = None,
    ) -> str:
        kwargs: dict = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "max_tokens": max_tokens,
        }
        if schema:
            kwargs["response_format"] = {
                "type": "json_schema",
                "json_schema": {
                    "name": schema["name"],
                    "strict": True,
                    "schema": schema["schema"],
                },
            }
        if reasoning_effort:
            kwargs["extra_body"] = {"reasoning_effort": reasoning_effort}

        last_error: Optional[Exception] = None
        for attempt in range(5):
            try:
                resp = self.client.chat.completions.create(**kwargs)
                usage = getattr(resp, "usage", None)
                self.last_usage = {
                    "input_tokens": getattr(usage, "prompt_tokens", None),
                    "output_tokens": getattr(usage, "completion_tokens", None),
                }
                content = resp.choices[0].message.content
                if not content:
                    raise SavantError("Savant returned an empty answer (the output cap may have been consumed by reasoning).")
                return content
            except SavantError:
                raise
            except Exception as exc:  # noqa: BLE001 - SDK error hierarchy varies
                last_error = exc
                status = getattr(exc, "status_code", None)
                if status in (429, 500, 502, 503, 504) and attempt < 4:
                    time.sleep(2 ** attempt + random.random())
                    continue
                raise SavantError(f"Savant request failed: {exc}") from exc
        raise SavantError(f"Savant request failed after retries: {last_error}")
