"""Batch job creation, status polling, and end-to-end orchestration.

This module ties together file upload, batch creation, status polling,
and result retrieval into a single cohesive pipeline.
"""

from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from groq import Groq

from ..file_manager.downloader import download_results
from ..file_manager.uploader import upload_jsonl

logger = logging.getLogger(__name__)

# Batch terminal states — polling stops once one of these is reached.
TERMINAL_STATES = {"completed", "failed", "expired", "cancelled"}


def create_batch(
    client: Groq,
    input_file_id: str,
    completion_window: str = "24h",
    metadata: Optional[Dict[str, str]] = None,
) -> str:
    """Create a batch job from a previously uploaded JSONL file.

    Args:
        client: Authenticated Groq client.
        input_file_id: File ID returned by :func:`upload_jsonl`.
        completion_window: Processing deadline (``"24h"`` to ``"7d"``).
        metadata: Optional key-value metadata to attach to the batch.

    Returns:
        The batch ID (``str``).
    """
    logger.info(
        "Creating batch (input_file_id=%s, window=%s) ...",
        input_file_id,
        completion_window,
    )

    response = client.batches.create(
        input_file_id=input_file_id,
        endpoint="/v1/chat/completions",
        completion_window=completion_window,
        metadata=metadata,
    )

    batch_id = response.id
    logger.info("Batch created: id=%s, status=%s", batch_id, response.status)
    return batch_id


def poll_batch(
    client: Groq,
    batch_id: str,
    poll_interval: float = 10.0,
    max_polls: int = 1000,
) -> Dict[str, Any]:
    """Poll a batch until it reaches a terminal state.

    Args:
        client: Authenticated Groq client.
        batch_id: The batch ID to monitor.
        poll_interval: Seconds between status checks.
        max_polls: Maximum number of polling attempts before giving up.

    Returns:
        A dict with ``status``, ``output_file_id``, ``error_file_id``,
        and ``request_counts`` from the final retrieve call.

    Raises:
        TimeoutError: If the batch does not reach a terminal state
            within *max_polls* attempts.
    """
    logger.info("Polling batch %s every %.1fs ...", batch_id, poll_interval)

    for attempt in range(1, max_polls + 1):
        response = client.batches.retrieve(batch_id)
        status = response.status
        counts = response.request_counts

        progress = ""
        if counts:
            progress = f" [{counts.completed}/{counts.total} completed, {counts.failed} failed]"

        logger.info("Poll %d: status=%s%s", attempt, status, progress)

        if status in TERMINAL_STATES:
            return {
                "status": status,
                "output_file_id": response.output_file_id,
                "error_file_id": response.error_file_id,
                "request_counts": {
                    "completed": counts.completed if counts else 0,
                    "failed": counts.failed if counts else 0,
                    "total": counts.total if counts else 0,
                },
            }

        time.sleep(poll_interval)

    raise TimeoutError(
        f"Batch {batch_id} did not complete after {max_polls} polls "
        f"({max_polls * poll_interval:.0f}s)."
    )


def run_batch_pipeline(
    client: Groq,
    input_file: Path,
    completion_window: str = "24h",
    poll_interval: float = 10.0,
    output_file: Optional[Path] = None,
    metadata: Optional[Dict[str, str]] = None,
) -> List[Dict[str, Any]]:
    """Run the full batch processing pipeline end-to-end.

    Steps:
        1. Upload the JSONL input file.
        2. Create a batch job.
        3. Poll until the batch completes (or fails).
        4. Download and parse the results.

    Args:
        client: Authenticated Groq client.
        input_file: Path to the JSONL input file.
        completion_window: Processing deadline (``"24h"`` to ``"7d"``).
        poll_interval: Seconds between status polls.
        output_file: Optional path to save the raw output JSONL.
        metadata: Optional metadata to attach to the batch.

    Returns:
        A list of parsed result dicts from the completed batch.

    Raises:
        RuntimeError: If the batch finishes in a non-completed state.
    """
    # Step 1: Upload
    file_id = upload_jsonl(client, input_file)

    # Step 2: Create batch
    batch_id = create_batch(client, file_id, completion_window, metadata)

    # Step 3: Poll
    result = poll_batch(client, batch_id, poll_interval)

    if result["status"] != "completed":
        raise RuntimeError(
            f"Batch {batch_id} finished with status '{result['status']}'. "
            f"Request counts: {result['request_counts']}"
        )

    # Step 4: Download results
    output_file_id = result["output_file_id"]
    if not output_file_id:
        raise RuntimeError(
            f"Batch {batch_id} completed but no output_file_id was returned."
        )

    results = download_results(client, output_file_id, save_path=output_file)

    logger.info(
        "Pipeline complete: %d results retrieved (batch=%s)",
        len(results),
        batch_id,
    )
    return results
