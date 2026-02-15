"""Download batch result files from Groq."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

from groq import Groq

logger = logging.getLogger(__name__)


def download_results(
    client: Groq,
    output_file_id: str,
    save_path: Optional[Path] = None,
) -> List[Dict[str, Any]]:
    """Download and parse the batch output file.

    Args:
        client: Authenticated Groq client.
        output_file_id: The ``output_file_id`` from a completed batch.
        save_path: Optional path to save the raw JSONL content to disk.

    Returns:
        A list of parsed result dicts, one per request in the batch.
        Each dict contains ``custom_id``, ``response`` (with ``status_code``
        and ``body``), and optionally ``error``.
    """
    logger.info("Downloading results for file_id=%s ...", output_file_id)

    binary_response = client.files.content(output_file_id)
    raw_bytes = binary_response.content
    content = raw_bytes.decode("utf-8")

    if save_path:
        save_path = Path(save_path)
        save_path.parent.mkdir(parents=True, exist_ok=True)
        save_path.write_text(content, encoding="utf-8")
        logger.info("Saved raw results to %s", save_path)

    results: List[Dict[str, Any]] = []
    for line_num, line in enumerate(content.strip().splitlines(), start=1):
        line = line.strip()
        if not line:
            continue
        try:
            results.append(json.loads(line))
        except json.JSONDecodeError as exc:
            logger.warning("Skipping malformed line %d: %s", line_num, exc)

    logger.info("Parsed %d results from output file", len(results))
    return results
