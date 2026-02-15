"""Tests for the JSONL input builder."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from src.input.jsonl_builder import build_jsonl, build_request_line, write_jsonl


class TestBuildRequestLine:
    def test_minimal_request(self):
        line = build_request_line(
            custom_id="test-001",
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": "Hello"}],
        )
        assert line["custom_id"] == "test-001"
        assert line["method"] == "POST"
        assert line["url"] == "/v1/chat/completions"
        assert line["body"]["model"] == "llama-3.3-70b-versatile"
        assert line["body"]["messages"] == [{"role": "user", "content": "Hello"}]
        assert "temperature" not in line["body"]
        assert "max_completion_tokens" not in line["body"]

    def test_with_optional_params(self):
        line = build_request_line(
            custom_id="test-002",
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": "Hi"}],
            temperature=0.5,
            max_completion_tokens=100,
        )
        assert line["body"]["temperature"] == 0.5
        assert line["body"]["max_completion_tokens"] == 100


class TestBuildJsonl:
    def test_single_prompt(self):
        results = build_jsonl(prompts=["Hello world"], model="test-model")
        assert len(results) == 1
        assert results[0]["custom_id"] == "req-0000"
        assert results[0]["body"]["messages"] == [
            {"role": "user", "content": "Hello world"},
        ]

    def test_with_system_prompt(self):
        results = build_jsonl(
            prompts=["Test"],
            model="test-model",
            system_prompt="Be brief.",
        )
        messages = results[0]["body"]["messages"]
        assert len(messages) == 2
        assert messages[0] == {"role": "system", "content": "Be brief."}
        assert messages[1] == {"role": "user", "content": "Test"}

    def test_multiple_prompts(self):
        prompts = ["A", "B", "C"]
        results = build_jsonl(prompts=prompts, model="m")
        assert len(results) == 3
        for i, r in enumerate(results):
            assert r["custom_id"] == f"req-{i:04d}"

    def test_custom_id_prefix(self):
        results = build_jsonl(prompts=["X"], model="m", id_prefix="custom")
        assert results[0]["custom_id"] == "custom-0000"


class TestWriteJsonl:
    def test_write_and_read(self, tmp_path: Path):
        requests = build_jsonl(prompts=["A", "B"], model="m")
        output = tmp_path / "test.jsonl"
        result_path = write_jsonl(requests, output)

        assert result_path == output
        assert output.exists()

        lines = output.read_text().strip().splitlines()
        assert len(lines) == 2
        for line in lines:
            parsed = json.loads(line)
            assert "custom_id" in parsed
            assert "method" in parsed

    def test_creates_parent_dirs(self, tmp_path: Path):
        output = tmp_path / "nested" / "dir" / "test.jsonl"
        write_jsonl([], output)
        assert output.exists()
