"""Groq client initialization and configuration.

Handles creating a properly configured Groq client instance with
authentication, timeout, and retry settings suitable for batch workloads.
"""

from __future__ import annotations

import logging
import os
from typing import Optional

from groq import Groq

logger = logging.getLogger(__name__)


def create_client(
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
    timeout: float = 300.0,
    max_retries: int = 3,
) -> Groq:
    """Create and return a configured Groq client.

    Args:
        api_key: Groq API key. Falls back to the ``GROQ_API_KEY``
            environment variable when not provided.
        base_url: Override the default API base URL.
        timeout: Request timeout in seconds. Defaults to 300s to
            accommodate large file uploads (up to 100 MB).
        max_retries: Maximum number of retries for failed requests.

    Returns:
        A configured :class:`groq.Groq` client instance.

    Raises:
        ValueError: If no API key is found.
    """
    resolved_key = api_key or os.environ.get("GROQ_API_KEY")
    if not resolved_key:
        raise ValueError(
            "A Groq API key is required. Pass it via the 'api_key' argument "
            "or set the GROQ_API_KEY environment variable."
        )

    client = Groq(
        api_key=resolved_key,
        base_url=base_url,
        timeout=timeout,
        max_retries=max_retries,
    )
    logger.info("Groq client initialized (base_url=%s, timeout=%s)", base_url or "default", timeout)
    return client
