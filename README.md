# Local Phone Harness

Prototype tool harness for local phone LLMs such as a quantized Qwen 2B-class model.

The harness treats the model as an untrusted planner. The model can only emit structured JSON actions. Native code owns validation, policy, execution, and user confirmation.

## Current Prototype

- Strict `final` or `tool_call` JSON parser
- Tool registry with schemas and argument validation
- Policy layer with auto-allow, confirm, and deny decisions
- Bounded tool loop with one repair retry for malformed JSON
- Read-only tools:
  - `get_current_time`
  - `calculator`
  - `search_notes`
  - `get_note_detail`
- Side-effect tool:
  - `create_reminder`, gated by confirmation
- Explicitly denied destructive tool:
  - `delete_all_notes`, registered so policy-deny behavior is testable
- OpenAI-compatible HTTP model adapter for `llama.cpp` server style runtimes
- Scripted model adapter for deterministic tests

## Run

Python stdlib path, useful on the remote host:

```bash
python3 -m unittest discover -s python_tests
python3 -m harness_py.cli "Find my flight receipt"
python3 -m harness_py.eval
```

Node path:

```bash
npm test
npm start -- "Find my flight receipt"
```

By default both CLIs use a scripted model so the harness runs without a real LLM.

To connect a local Qwen GGUF served by `llama.cpp` from Node:

```bash
MODEL_ENDPOINT=http://127.0.0.1:8080/v1 \
MODEL_NAME=qwen3.5-2b-q4 \
npm start -- "Find my flight receipt"
```

To connect from the dependency-free Python implementation:

```bash
MODEL_ENDPOINT=http://127.0.0.1:8080/v1 \
MODEL_NAME=qwen3.5-2b-q4 \
python3 -m harness_py.cli "Find my flight receipt" --trace-json trace.json
```

The eval runner can use scripted responses or, for cases without `scriptedResponses`, the configured model endpoint:

```bash
python3 -m harness_py.eval --json --trace-dir traces
```

The Python implementation mirrors the same harness behavior for environments where Node is unavailable.

## Real Qwen Runtime Path

The remote host can run this without system packages by downloading a prebuilt llama.cpp binary into ignored local directories:

```bash
python3 scripts/setup_llama_cpp.py
python3 scripts/download_qwen_gguf.py
bash scripts/run_llama_server.sh
```

In another shell:

```bash
python3 scripts/probe_model_endpoint.py \
  --endpoint http://127.0.0.1:8080/v1 \
  --model qwen-local

MODEL_ENDPOINT=http://127.0.0.1:8080/v1 \
MODEL_NAME=qwen-local \
python3 -m harness_py.eval --cases eval/real_model_cases.json --trace-dir traces/real
```

The generated runtime/model/trace directories are ignored by git:

- `runtime/`
- `models/`
- `traces/`

## Model Contract

The model must return exactly one JSON object:

```json
{"type":"final","message":"Answer text"}
```

or:

```json
{"type":"tool_call","tool":"search_notes","arguments":{"query":"flight receipt","limit":3}}
```

The parser intentionally rejects prose around JSON. That keeps failures visible and measurable.

## iOS Mapping

This repository is executable as a development harness. The same boundaries map to iOS:

- `HttpModelClient` becomes a local Qwen runtime adapter using `llama.cpp`, MLX Swift, or Core ML.
- Tools become Swift wrappers around app-owned data and Apple frameworks.
- `PolicyEngine` maps to native permission checks and confirmation sheets.
- `create_reminder` maps to `EventKit` reminders after user confirmation.
- `search_notes` maps to app-owned notes, imported documents, or a local vector index.

See [docs/ios-integration.md](docs/ios-integration.md).
