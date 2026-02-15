#!/usr/bin/env python3
"""Minimal example: batch-process a handful of prompts via Groq.

Before running, set your API key:
    export GROQ_API_KEY="your-key-here"

Then:
    python examples/simple_batch.py
"""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure the project root is importable
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.batch.runner import run_batch_pipeline
from src.client.groq_client import create_client
from src.input.jsonl_builder import build_jsonl, write_jsonl


def main() -> None:
    # 1. Create a Groq client
    client = create_client()

    # 2. Define some prompts
    prompts = [
        "What is the capital of France?",
        "Explain photosynthesis in one sentence.",
        "Write a haiku about programming.",
    ]

    # 3. Build and write the JSONL input file
    requests = build_jsonl(
        prompts=prompts,
        model="llama-3.3-70b-versatile",
        system_prompt="Answer concisely.",
    )
    input_path = PROJECT_ROOT / "data" / "example_input.jsonl"
    write_jsonl(requests, input_path)

    # 4. Run the full pipeline (upload → create batch → poll → download)
    results = run_batch_pipeline(
        client=client,
        input_file=input_path,
        completion_window="24h",
        output_file=PROJECT_ROOT / "data" / "example_output.jsonl",
    )

    # 5. Print results
    for result in results:
        custom_id = result.get("custom_id", "?")
        body = result.get("response", {}).get("body", {})
        choices = body.get("choices", [])
        text = choices[0]["message"]["content"] if choices else "(no output)"
        print(f"[{custom_id}] {text}\n")


if __name__ == "__main__":
    main()
