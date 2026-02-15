"""Upload JSONL files to Groq for batch processing."""

from __future__ import annotations

import logging
from pathlib import Path

from groq import Groq

logger = logging.getLogger(__name__)


def upload_jsonl(client: Groq, file_path: Path) -> str:
    """Upload a JSONL file for batch processing.

    Args:
        client: Authenticated Groq client.
        file_path: Path to the ``.jsonl`` file to upload.

    Returns:
        The file ID (``str``) assigned by Groq, used as
        ``input_file_id`` when creating a batch.

    Raises:
        FileNotFoundError: If *file_path* does not exist.
        ValueError: If the file is empty.
    """
    file_path = Path(file_path)
    if not file_path.exists():
        raise FileNotFoundError(f"Input file not found: {file_path}")
    if file_path.stat().st_size == 0:
        raise ValueError(f"Input file is empty: {file_path}")

    logger.info("Uploading %s ...", file_path)

    with open(file_path, "rb") as f:
        response = client.files.create(file=f, purpose="batch")

    file_id = response.id
    logger.info(
        "Upload complete: file_id=%s, filename=%s, bytes=%s",
        file_id,
        response.filename,
        response.bytes,
    )
    return file_id
