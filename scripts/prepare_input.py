#!/usr/bin/env python3
"""Prepare a JSONL input file for Groq batch processing.

This script reads prompts from a text file or CSV and generates a
properly formatted JSONL file ready for upload.

Usage:
    # From a text file (one prompt per line):
    python scripts/prepare_input.py --prompts data/prompts.txt --output data/batch_input.jsonl

    # From a CSV file:
    python scripts/prepare_input.py --csv data/prompts.csv --prompt-column text --output data/batch_input.jsonl

    # With custom model and system prompt:
    python scripts/prepare_input.py --prompts data/prompts.txt \\
        --model llama-3.3-70b-versatile --system-prompt "Summarize concisely." \\
        --output data/batch_input.jsonl
"""

from __future__ import annotations

import argparse
import csv
import logging
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.input.jsonl_builder import build_jsonl, write_jsonl

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def load_prompts_from_text(path: Path) -> list[str]:
    """Load prompts from a plain text file (one per line)."""
    return [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def load_prompts_from_csv(path: Path, column: str) -> list[str]:
    """Load prompts from a CSV file column."""
    prompts = []
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if column not in (reader.fieldnames or []):
            raise ValueError(
                f"Column '{column}' not found in CSV. "
                f"Available columns: {reader.fieldnames}"
            )
        for row in reader:
            text = row[column].strip()
            if text:
                prompts.append(text)
    return prompts


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument("--prompts", type=Path, help="Text file with one prompt per line.")
    input_group.add_argument("--csv", type=Path, help="CSV file containing prompts.")

    parser.add_argument("--prompt-column", type=str, default="prompt", help="CSV column name (default: 'prompt').")
    parser.add_argument("--output", type=Path, required=True, help="Output JSONL file path.")
    parser.add_argument("--model", type=str, default="llama-3.3-70b-versatile", help="Groq model identifier.")
    parser.add_argument("--system-prompt", type=str, help="System prompt to prepend to each request.")
    parser.add_argument("--temperature", type=float, help="Sampling temperature (0-2).")
    parser.add_argument("--max-tokens", type=int, help="Max completion tokens per request.")
    parser.add_argument("--id-prefix", type=str, default="req", help="Prefix for custom IDs (default: 'req').")

    args = parser.parse_args()

    # Load prompts
    if args.prompts:
        prompts = load_prompts_from_text(args.prompts)
        logger.info("Loaded %d prompts from %s", len(prompts), args.prompts)
    else:
        prompts = load_prompts_from_csv(args.csv, args.prompt_column)
        logger.info("Loaded %d prompts from %s (column=%s)", len(prompts), args.csv, args.prompt_column)

    if not prompts:
        logger.error("No prompts found in the input file.")
        sys.exit(1)

    # Build and write JSONL
    requests = build_jsonl(
        prompts=prompts,
        model=args.model,
        system_prompt=args.system_prompt,
        temperature=args.temperature,
        max_completion_tokens=args.max_tokens,
        id_prefix=args.id_prefix,
    )

    output_path = write_jsonl(requests, args.output)
    print(f"Created JSONL file: {output_path} ({len(requests)} requests)")


if __name__ == "__main__":
    main()
