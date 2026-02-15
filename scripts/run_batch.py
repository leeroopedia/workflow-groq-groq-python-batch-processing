#!/usr/bin/env python3
"""Run the Groq batch processing pipeline end-to-end.

Usage:
    # Process a list of prompts from a text file (one per line):
    python scripts/run_batch.py --prompts data/prompts.txt

    # Use a pre-built JSONL input file:
    python scripts/run_batch.py --input data/batch_input.jsonl

    # Specify a config file:
    python scripts/run_batch.py --prompts data/prompts.txt --config config/default.yaml

    # Override model and completion window:
    python scripts/run_batch.py --prompts data/prompts.txt \\
        --model llama-3.3-70b-versatile --window 24h
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

import yaml

# Ensure the project root is on sys.path so we can import src.*
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.batch.runner import run_batch_pipeline
from src.client.groq_client import create_client
from src.input.jsonl_builder import build_jsonl, write_jsonl

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def load_config(config_path: Path) -> dict:
    """Load a YAML configuration file."""
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_prompts(prompts_path: Path) -> list[str]:
    """Load prompts from a text file (one prompt per line)."""
    text = prompts_path.read_text(encoding="utf-8")
    return [line.strip() for line in text.splitlines() if line.strip()]


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument(
        "--prompts",
        type=Path,
        help="Path to a text file with one prompt per line.",
    )
    input_group.add_argument(
        "--input",
        type=Path,
        dest="input_file",
        help="Path to a pre-built JSONL input file.",
    )

    parser.add_argument(
        "--config",
        type=Path,
        default=PROJECT_ROOT / "config" / "default.yaml",
        help="Path to YAML config file (default: config/default.yaml).",
    )
    parser.add_argument("--model", type=str, help="Override the model from config.")
    parser.add_argument("--system-prompt", type=str, help="Override the system prompt.")
    parser.add_argument("--window", type=str, help="Override completion window (e.g. 24h, 7d).")
    parser.add_argument("--poll-interval", type=float, help="Override poll interval in seconds.")
    parser.add_argument("--output", type=Path, help="Override output file path.")
    parser.add_argument("--api-key", type=str, help="Groq API key (or set GROQ_API_KEY env var).")
    parser.add_argument("-v", "--verbose", action="store_true", help="Enable debug logging.")

    args = parser.parse_args()

    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    # Load config
    cfg = {}
    if args.config.exists():
        cfg = load_config(args.config)
        logger.info("Loaded config from %s", args.config)

    # Resolve parameters (CLI overrides > config > defaults)
    model = args.model or cfg.get("model", "llama-3.3-70b-versatile")
    system_prompt = args.system_prompt or cfg.get("system_prompt")
    completion_window = args.window or cfg.get("batch", {}).get("completion_window", "24h")
    poll_interval = args.poll_interval or cfg.get("batch", {}).get("poll_interval", 10.0)
    gen_cfg = cfg.get("generation", {})
    temperature = gen_cfg.get("temperature")
    max_tokens = gen_cfg.get("max_completion_tokens")
    paths_cfg = cfg.get("paths", {})

    # Initialize client
    client = create_client(api_key=args.api_key)

    # Prepare input file
    if args.prompts:
        prompts = load_prompts(args.prompts)
        if not prompts:
            logger.error("No prompts found in %s", args.prompts)
            sys.exit(1)

        logger.info("Loaded %d prompts from %s", len(prompts), args.prompts)

        requests = build_jsonl(
            prompts=prompts,
            model=model,
            system_prompt=system_prompt,
            temperature=temperature,
            max_completion_tokens=max_tokens,
        )

        input_path = PROJECT_ROOT / paths_cfg.get("input_file", "data/batch_input.jsonl")
        write_jsonl(requests, input_path)
    else:
        input_path = args.input_file
        if not input_path.exists():
            logger.error("Input file not found: %s", input_path)
            sys.exit(1)

    # Determine output path
    output_path = args.output or (PROJECT_ROOT / paths_cfg.get("output_file", "data/batch_output.jsonl"))

    # Run pipeline
    results = run_batch_pipeline(
        client=client,
        input_file=input_path,
        completion_window=completion_window,
        poll_interval=poll_interval,
        output_file=output_path,
    )

    # Print summary
    print(f"\n{'='*60}")
    print(f"Batch processing complete: {len(results)} results")
    print(f"Output saved to: {output_path}")
    print(f"{'='*60}\n")

    # Print first few results as preview
    for result in results[:3]:
        custom_id = result.get("custom_id", "?")
        response_body = result.get("response", {}).get("body", {})
        choices = response_body.get("choices", [])
        content = choices[0]["message"]["content"] if choices else "(no content)"
        # Truncate long responses for preview
        if len(content) > 200:
            content = content[:200] + "..."
        print(f"[{custom_id}] {content}\n")

    if len(results) > 3:
        print(f"... and {len(results) - 3} more results")


if __name__ == "__main__":
    main()
