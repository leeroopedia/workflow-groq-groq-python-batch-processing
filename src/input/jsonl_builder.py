"""JSONL input file builder for Groq batch requests.

Each line in the JSONL file represents a single chat completion request
with a unique ``custom_id``, the HTTP method, the API endpoint path, and
the request body containing model and messages.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

logger = logging.getLogger(__name__)


def build_request_line(
    custom_id: str,
    model: str,
    messages: List[Dict[str, str]],
    temperature: Optional[float] = None,
    max_completion_tokens: Optional[int] = None,
) -> Dict[str, Any]:
    """Build a single JSONL request object.

    Args:
        custom_id: Unique identifier for this request, used to match
            results back to the original input.
        model: Groq model identifier (e.g. ``"llama-3.3-70b-versatile"``).
        messages: List of message dicts with ``role`` and ``content`` keys.
        temperature: Sampling temperature (0-2). Omitted if ``None``.
        max_completion_tokens: Maximum tokens to generate. Omitted if ``None``.

    Returns:
        A dict representing one line of the batch JSONL input file.
    """
    body: Dict[str, Any] = {
        "model": model,
        "messages": messages,
    }
    if temperature is not None:
        body["temperature"] = temperature
    if max_completion_tokens is not None:
        body["max_completion_tokens"] = max_completion_tokens

    return {
        "custom_id": custom_id,
        "method": "POST",
        "url": "/v1/chat/completions",
        "body": body,
    }


def build_jsonl(
    prompts: Sequence[str],
    model: str = "llama-3.3-70b-versatile",
    system_prompt: Optional[str] = None,
    temperature: Optional[float] = None,
    max_completion_tokens: Optional[int] = None,
    id_prefix: str = "req",
) -> List[Dict[str, Any]]:
    """Build a list of batch request objects from a sequence of user prompts.

    This is a convenience wrapper around :func:`build_request_line` that
    assigns sequential ``custom_id`` values and optionally prepends a
    system message.

    Args:
        prompts: User prompts to include in the batch.
        model: Groq model identifier.
        system_prompt: Optional system message prepended to every request.
        temperature: Sampling temperature.
        max_completion_tokens: Maximum tokens to generate per request.
        id_prefix: Prefix for auto-generated custom IDs.

    Returns:
        A list of request dicts ready to be serialized to JSONL.
    """
    requests: List[Dict[str, Any]] = []
    for idx, prompt in enumerate(prompts):
        messages: List[Dict[str, str]] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        line = build_request_line(
            custom_id=f"{id_prefix}-{idx:04d}",
            model=model,
            messages=messages,
            temperature=temperature,
            max_completion_tokens=max_completion_tokens,
        )
        requests.append(line)

    logger.info("Built %d batch request lines", len(requests))
    return requests


def write_jsonl(requests: List[Dict[str, Any]], output_path: Path) -> Path:
    """Serialize request objects to a JSONL file.

    Args:
        requests: List of request dicts (from :func:`build_jsonl`).
        output_path: Path to write the ``.jsonl`` file.

    Returns:
        The path to the written file.
    """
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, "w", encoding="utf-8") as f:
        for req in requests:
            f.write(json.dumps(req, ensure_ascii=False) + "\n")

    size_mb = output_path.stat().st_size / (1024 * 1024)
    logger.info("Wrote JSONL file: %s (%.2f MB, %d requests)", output_path, size_mb, len(requests))

    if size_mb > 100:
        logger.warning("File exceeds the 100 MB limit for Groq batch uploads")

    return output_path
