"""Shared helpers for OpenAI-compatible HTTP providers.

vLLM / llama.cpp server / SGLang all speak this dialect (AGENT.md §26).
Business logic never touches these HTTP details.
"""

from __future__ import annotations

import base64
import json
import mimetypes
import re
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import httpx

from ...config import ModelEndpointConfig
from ...errors import ProviderError


def is_local_ollama(cfg: ModelEndpointConfig) -> bool:
    """True only for the user's loopback Ollama OpenAI-compatible endpoint."""
    if not cfg.base_url:
        return False
    try:
        parsed = urlsplit(cfg.base_url)
        return (
            parsed.scheme in {"http", "https"}
            and parsed.hostname in {"127.0.0.1", "localhost", "::1"}
            and parsed.port == 11434
        )
    except ValueError:
        return False


async def unload_ollama_model(cfg: ModelEndpointConfig) -> None:
    """Release an Ollama model's VRAM immediately after its AI Director phase."""
    if not is_local_ollama(cfg):
        return
    parsed = urlsplit(cfg.base_url or "")
    base_url = f"{parsed.scheme}://{parsed.netloc}"
    try:
        async with httpx.AsyncClient(base_url=base_url, timeout=20.0) as client:
            response = await client.post(
                "/api/generate",
                json={
                    "model": cfg.model,
                    "prompt": "",
                    "stream": False,
                    "keep_alive": 0,
                },
            )
            if response.status_code >= 400:
                raise ProviderError(
                    f"Ollama model unload HTTP {response.status_code}: {response.text[:300]}"
                )
    except httpx.HTTPError as exc:
        raise ProviderError(f"could not release local Ollama model {cfg.model}: {exc}") from exc


def make_client(cfg: ModelEndpointConfig, timeout: float = 600.0) -> httpx.AsyncClient:
    if not cfg.base_url:
        raise ProviderError(f"provider '{cfg.provider}' requires base_url")
    headers = {}
    if cfg.api_key:
        headers["Authorization"] = f"Bearer {cfg.api_key}"
    # Big local models can legitimately take minutes per request;
    # extra.request_timeout overrides the default.
    timeout = float((cfg.extra or {}).get("request_timeout", timeout))
    return httpx.AsyncClient(base_url=cfg.base_url, headers=headers, timeout=timeout)


async def chat_completion(
    client: httpx.AsyncClient,
    model: str,
    messages: list[dict[str, Any]],
    *,
    response_format: dict[str, Any] | None = None,
    temperature: float = 0.4,
    max_tokens: int | None = None,
    extra_fields: dict[str, Any] | None = None,
) -> str:
    payload: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
    }
    if response_format is not None:
        payload["response_format"] = response_format
    if max_tokens is not None:
        payload["max_tokens"] = max_tokens
    if extra_fields:
        payload.update(extra_fields)

    try:
        response = await client.post("/chat/completions", json=payload)
    except httpx.ConnectError as exc:
        raise ProviderError(
            f"cannot reach the LLM server at {client.base_url} ({exc}). "
            "Is it running? For the director, set provider: llama-server in "
            "config/models.yaml to have AI Director start it automatically "
            "(requires llama.cpp installed)."
        ) from exc
    except httpx.HTTPError as exc:
        # str(ReadTimeout) is empty — always include the exception type.
        raise ProviderError(
            f"chat completion request failed: {type(exc).__name__}: {exc}"
        ) from exc
    if response.status_code >= 400:
        raise ProviderError(
            f"chat completion HTTP {response.status_code}: {response.text[:500]}"
        )
    data = response.json()
    try:
        content = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise ProviderError(f"malformed chat completion response: {data}") from exc
    if content is None:
        raise ProviderError("chat completion returned empty content")
    return content


def image_to_data_url(path: Path) -> str:
    mime = mimetypes.guess_type(str(path))[0] or "image/jpeg"
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{data}"


_JSON_BLOCK = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)


def extract_json_object(text: str) -> dict[str, Any]:
    """Pull a JSON object out of model output.

    This is schema-repair plumbing (fenced blocks, surrounding prose), not
    free-text parsing of meaning — meaning always goes through pydantic
    validation afterwards (AGENT.md §28).

    The function extracts the first valid JSON object it can find;
    it does NOT reconstruct or guess at missing fields.
    """

    candidates: list[str] = []
    stripped = text.strip()

    # 1. Pure JSON at the start
    if stripped.startswith("{"):
        candidates.append(stripped)

    # 2. Fenced JSON blocks (```json ... ``` or ``` ... ```
    for m in _JSON_BLOCK.finditer(text):
        block = m.group(1).strip()
        if block.startswith("{"):
            candidates.append(block)

    # 3. Standalone JSON: earliest { ... } pair that parses as a dict
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        candidate = text[start : end + 1]
        # Only add if it has a reasonable chance of being valid;
        # json.loads will reject truly malformed strings.
        try:
            obj = json.loads(candidate)
            if isinstance(obj, dict):
                candidates.append(candidate)
        except json.JSONDecodeError:
            pass  # not a valid dict — skip, don't invent a partial recovery

    # 4. Prose-surrounded JSON: find the smallest valid dict candidate
    #    by trying each candidate and preferring the one that parses cleanly.

    last_error: Exception | None = None
    for candidate in candidates:
        try:
            obj = json.loads(candidate)
        except json.JSONDecodeError as exc:
            last_error = exc
            continue
        if isinstance(obj, dict):
            return obj

    # Classification: help the caller understand why we failed
    if last_error is not None:
        raise ProviderError(f"no JSON object found in model output: {last_error}")
    raise ProviderError("no JSON object found in model output")
