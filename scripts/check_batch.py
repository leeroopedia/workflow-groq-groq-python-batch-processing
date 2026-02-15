#!/usr/bin/env python3
"""Check the status of an existing Groq batch job.

Usage:
    python scripts/check_batch.py BATCH_ID
    python scripts/check_batch.py BATCH_ID --poll
    python scripts/check_batch.py BATCH_ID --download --output data/results.jsonl
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.batch.runner import poll_batch
from src.client.groq_client import create_client
from src.file_manager.downloader import download_results

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("batch_id", help="The batch ID to check.")
    parser.add_argument(
        "--poll",
        action="store_true",
        help="Poll continuously until the batch reaches a terminal state.",
    )
    parser.add_argument(
        "--poll-interval",
        type=float,
        default=10.0,
        help="Seconds between polls (default: 10).",
    )
    parser.add_argument(
        "--download",
        action="store_true",
        help="Download results if the batch is completed.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=PROJECT_ROOT / "data" / "batch_output.jsonl",
        help="Path to save downloaded results.",
    )
    parser.add_argument("--api-key", type=str, help="Groq API key.")

    args = parser.parse_args()
    client = create_client(api_key=args.api_key)

    if args.poll:
        result = poll_batch(client, args.batch_id, poll_interval=args.poll_interval)
    else:
        response = client.batches.retrieve(args.batch_id)
        counts = response.request_counts
        result = {
            "status": response.status,
            "output_file_id": response.output_file_id,
            "error_file_id": response.error_file_id,
            "request_counts": {
                "completed": counts.completed if counts else 0,
                "failed": counts.failed if counts else 0,
                "total": counts.total if counts else 0,
            },
        }

    print(json.dumps(result, indent=2))

    if args.download and result["status"] == "completed" and result["output_file_id"]:
        results = download_results(client, result["output_file_id"], save_path=args.output)
        print(f"\nDownloaded {len(results)} results to {args.output}")


if __name__ == "__main__":
    main()
