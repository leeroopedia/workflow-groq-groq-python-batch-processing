#!/usr/bin/env python3
"""Example: build a custom JSONL file with per-request parameters.

Shows how to use the low-level ``build_request_line`` function to create
batch requests with different settings per prompt.

Usage:
    export GROQ_API_KEY="your-key-here"
    python examples/custom_jsonl.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.input.jsonl_builder import build_request_line, write_jsonl


def main() -> None:
    # Build individual requests with different parameters
    requests = [
        build_request_line(
            custom_id="creative-001",
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": "You are a creative writer."},
                {"role": "user", "content": "Write a short poem about the ocean."},
            ],
            temperature=1.2,
            max_completion_tokens=256,
        ),
        build_request_line(
            custom_id="factual-001",
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": "You are a factual assistant."},
                {"role": "user", "content": "List the planets in our solar system."},
            ],
            temperature=0.0,
            max_completion_tokens=128,
        ),
        build_request_line(
            custom_id="code-001",
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": "You are a Python expert."},
                {"role": "user", "content": "Write a function to reverse a linked list."},
            ],
            temperature=0.2,
            max_completion_tokens=512,
        ),
    ]

    output_path = PROJECT_ROOT / "data" / "custom_input.jsonl"
    write_jsonl(requests, output_path)

    # Preview the file
    print(f"Created {output_path} with {len(requests)} requests:\n")
    for req in requests:
        print(json.dumps(req, indent=2))
        print()


if __name__ == "__main__":
    main()
