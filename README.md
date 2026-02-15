# Groq Batch Processing

> Process hundreds or thousands of chat completion requests asynchronously through Groq's batch API for high-throughput, cost-efficient LLM inference.

## Overview

### What is this?

This project provides a complete pipeline for submitting bulk chat completion requests to Groq's batch processing API. Instead of making individual API calls one at a time, you package all your requests into a single JSONL file, upload it, and let Groq process them asynchronously in the background. You get all the results back when processing is done.

### Why use this?

When you have a large number of prompts to process — dataset annotation, content generation, evaluation runs — sending them one by one is slow and inefficient. Groq's batch API is built for these offline workloads: you trade real-time latency for higher throughput. This project handles the full lifecycle (file preparation, upload, job management, polling, result download) so you don't have to wire it up yourself.

### When to use this?

Use this workflow when:

- You have **many requests** (tens to thousands) that don't need immediate responses
- **Latency is not critical** — you can wait hours or days for results
- You want **throughput over speed** for offline processing tasks

**Example use cases:**

- Annotating or labeling a dataset with LLM-generated tags
- Bulk content generation (product descriptions, summaries, translations)
- Running evaluation pipelines across many test prompts
- Data enrichment — adding structured fields to existing records

---

## Quick Start

### Prerequisites

- Python 3.10+
- A [Groq API key](https://console.groq.com/keys)

### Installation

```bash
git clone https://github.com/leeroopedia/workflow-groq-groq-python-batch-processing.git
cd workflow-groq-groq-python-batch-processing
pip install -r requirements.txt
```

### Set your API key

```bash
export GROQ_API_KEY="your-key-here"
```

### Basic Usage

**Option A: From a list of prompts**

Create a text file with one prompt per line:

```text
# data/prompts.txt
What is the capital of France?
Explain photosynthesis in one sentence.
Write a haiku about programming.
```

Run the pipeline:

```bash
python scripts/run_batch.py --prompts data/prompts.txt
```

**Option B: From a pre-built JSONL file**

```bash
python scripts/prepare_input.py --prompts data/prompts.txt --output data/batch_input.jsonl
python scripts/run_batch.py --input data/batch_input.jsonl
```

---

## Project Structure

```
workflow-groq-groq-python-batch-processing/
├── README.md
├── requirements.txt
├── .gitignore
├── config/
│   └── default.yaml            # Default pipeline configuration
├── src/
│   ├── __init__.py
│   ├── client/                 # Groq SDK client setup
│   │   ├── __init__.py
│   │   └── groq_client.py
│   ├── input/                  # JSONL input file construction
│   │   ├── __init__.py
│   │   └── jsonl_builder.py
│   ├── file_manager/           # File upload and download
│   │   ├── __init__.py
│   │   ├── uploader.py
│   │   └── downloader.py
│   └── batch/                  # Batch creation, polling, orchestration
│       ├── __init__.py
│       └── runner.py
├── scripts/
│   ├── run_batch.py            # End-to-end pipeline entry point
│   ├── prepare_input.py        # Build JSONL from prompts/CSV
│   └── check_batch.py          # Check status of an existing batch
├── examples/
│   ├── simple_batch.py         # Minimal working example
│   └── custom_jsonl.py         # Per-request parameter customization
└── tests/
    ├── __init__.py
    └── test_jsonl_builder.py   # Unit tests for input builder
```

**Why this structure?**

This is a data processing pipeline with distinct stages (prepare, upload, process, download), so the code is organized by responsibility. The `src/` package separates client setup, input preparation, file I/O, and batch orchestration into focused modules. Entry points in `scripts/` provide different ways to interact with the pipeline depending on the use case.

---

## Configuration

The pipeline reads settings from `config/default.yaml`. CLI arguments override config values.

### Key Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `model` | Groq model for chat completions | `llama-3.3-70b-versatile` |
| `system_prompt` | System message prepended to every request | `You are a helpful assistant.` |
| `batch.completion_window` | Processing deadline (`24h` to `7d`) | `24h` |
| `batch.poll_interval` | Seconds between status checks | `10.0` |
| `generation.temperature` | Sampling temperature (0-2) | Model default |
| `generation.max_completion_tokens` | Max tokens to generate per request | Model default |
| `paths.input_file` | JSONL input file location | `data/batch_input.jsonl` |
| `paths.output_file` | JSONL output file location | `data/batch_output.jsonl` |

---

## Detailed Usage

### Step-by-Step Guide

The batch processing workflow has six stages:

1. **Client Initialization** — Create an authenticated Groq client
2. **Input File Preparation** — Build a JSONL file where each line is a chat completion request
3. **File Upload** — Upload the JSONL to Groq's file storage (`purpose="batch"`)
4. **Batch Creation** — Submit the uploaded file as a batch job
5. **Status Polling** — Monitor progress until the batch completes
6. **Results Retrieval** — Download the output file and parse individual results

The `run_batch.py` script handles all six steps automatically. For finer control, use the modules directly:

```python
from src.client.groq_client import create_client
from src.input.jsonl_builder import build_jsonl, write_jsonl
from src.file_manager.uploader import upload_jsonl
from src.batch.runner import create_batch, poll_batch
from src.file_manager.downloader import download_results

client = create_client()

# Prepare input
requests = build_jsonl(prompts=["Hello", "World"], model="llama-3.3-70b-versatile")
write_jsonl(requests, "data/input.jsonl")

# Upload and run
file_id = upload_jsonl(client, "data/input.jsonl")
batch_id = create_batch(client, file_id, completion_window="24h")
result = poll_batch(client, batch_id)

# Download
if result["status"] == "completed":
    results = download_results(client, result["output_file_id"])
    for r in results:
        print(r["custom_id"], r["response"]["body"]["choices"][0]["message"]["content"])
```

### JSONL Input Format

Each line in the input file must be a JSON object with this structure:

```json
{
  "custom_id": "req-0001",
  "method": "POST",
  "url": "/v1/chat/completions",
  "body": {
    "model": "llama-3.3-70b-versatile",
    "messages": [
      {"role": "system", "content": "You are a helpful assistant."},
      {"role": "user", "content": "What is the capital of France?"}
    ]
  }
}
```

- `custom_id` — unique ID to match results back to requests
- `method` — always `"POST"`
- `url` — always `"/v1/chat/completions"`
- `body` — standard chat completion parameters (model, messages, temperature, etc.)

Maximum file size: **100 MB**.

### Checking an Existing Batch

```bash
# One-shot status check
python scripts/check_batch.py batch_abc123

# Poll until completion
python scripts/check_batch.py batch_abc123 --poll

# Poll and download results
python scripts/check_batch.py batch_abc123 --poll --download --output data/results.jsonl
```

### Preparing Input from CSV

```bash
python scripts/prepare_input.py --csv data/dataset.csv --prompt-column text --output data/batch_input.jsonl
```

### Advanced Options

All CLI flags for `run_batch.py`:

```
--prompts PATH       Text file with one prompt per line
--input PATH         Pre-built JSONL input file
--config PATH        YAML config file (default: config/default.yaml)
--model MODEL        Override model
--system-prompt TEXT Override system prompt
--window WINDOW      Completion window (e.g. 24h, 7d)
--poll-interval SEC  Seconds between polls
--output PATH        Output file path
--api-key KEY        Groq API key
-v, --verbose        Enable debug logging
```

---

## Development

### Running Tests

```bash
pip install pytest
pytest tests/ -v
```

### Code Style

The codebase uses type hints throughout. Format with your preferred formatter (e.g. `black`, `ruff`).

---

## References

- [Groq Python SDK](https://github.com/groq/groq-python) — Official Python client
- [Groq Batch API Documentation](https://console.groq.com/docs/batch) — API reference for batch processing
- [Groq API Console](https://console.groq.com/) — API key management and usage dashboard

---

## License

MIT
