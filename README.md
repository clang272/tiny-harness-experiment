# Local Phone Harness

Experimental tool-calling harness for local phone-sized language models.

This is a work-in-progress repo for testing how useful a quantized 2B-class model can be when it runs with a strict native-tool boundary instead of broad agentic access. The model is treated as an untrusted planner: it can ask for a tool call by emitting JSON, but the harness owns parsing, validation, policy, execution, confirmation, and result feedback.

The current development target is Qwen 3.5 2B in GGUF format through `llama.cpp`. The longer-term target is an iOS app, but this repo is still the harness core and testbed, not a finished mobile app.

## Status

This is not production software. It is an experimental prototype with rough edges:

- The tool set is intentionally tiny.
- The evals are small and mostly meant to catch obvious regressions.
- The real-model path has been tested with a local `llama.cpp` server, but model behavior can change with quantization, prompts, and runtime versions.
- The iOS integration is documented, not implemented here yet.
- The policy layer is useful for experiments, not a complete app security review.

## Why This Exists

Small local models can be useful on phones, but only if the environment is constrained:

- small, explicit tool list
- strict JSON action contract
- deterministic schema validation
- local policy layer
- confirmation for side effects
- compact tool results
- repeatable evals

This repo is a working prototype of that idea.

## What Works Right Now

- Strict `final` / `tool_call` model-action parser
- Single fenced-JSON normalization for local models that wrap valid JSON in markdown
- Tool registry with schemas and argument validation
- Policy engine with `allow`, `confirm`, and `deny` decisions
- Bounded tool loop with one repair attempt for malformed model output
- Deterministic termination for policy-denied tools
- OpenAI-compatible HTTP adapter for `llama.cpp` server-style runtimes
- Scripted model adapter for deterministic tests
- Python implementation with no third-party runtime dependencies
- Node implementation for parity and quick local experimentation
- Scripted and real-model evaluation cases

Included tools:

- `get_current_time`
- `calculator`
- `search_notes`
- `get_note_detail`
- `create_reminder`, confirmation-gated
- `delete_all_notes`, registered only to prove policy denial

## Basic Shape

```text
User request
  -> local model
  -> JSON action parser
  -> tool registry and schema validator
  -> policy engine
  -> native-style tool executor
  -> compact tool result
  -> local model final response
```

The model never executes code in this harness and never gets direct access to app data. It only sees tool descriptions and compact JSON results.

## Model Contract

The model is asked to return exactly one JSON object.

Direct answer:

```json
{"type":"final","message":"Answer text"}
```

Tool call:

```json
{"type":"tool_call","tool":"search_notes","arguments":{"query":"flight receipt","limit":5}}
```

The parser rejects prose around JSON. It accepts a single markdown-fenced JSON object because small local models sometimes produce that despite explicit instructions.

## Quick Start

Python path, no third-party dependencies:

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

By default both CLIs use scripted model responses, so the harness runs without a real LLM.

## Try It With Qwen 3.5 2B GGUF

Download a prebuilt `llama.cpp` server and a Qwen 3.5 2B GGUF model into ignored local directories. This is the easiest current way to reproduce the real-model path:

```bash
python3 scripts/setup_llama_cpp.py
python3 scripts/download_qwen_gguf.py
```

Start the model server:

```bash
PORT=18080 bash scripts/run_llama_server.sh
```

In another shell, probe the endpoint:

```bash
python3 scripts/probe_model_endpoint.py \
  --endpoint http://127.0.0.1:18080/v1 \
  --model qwen-local \
  --prompt "Find my flight receipt"
```

Run the small real-model eval set:

```bash
MODEL_ENDPOINT=http://127.0.0.1:18080/v1 \
MODEL_NAME=qwen-local \
python3 -m harness_py.eval \
  --cases eval/real_model_cases.json \
  --trace-dir traces/real
```

Generated runtime files are intentionally ignored:

- `runtime/`
- `models/`
- `traces/`
- `*.gguf`

## Evals

Scripted evals:

```bash
python3 -m harness_py.eval
```

JSON summary:

```bash
python3 -m harness_py.eval --json
```

Real model evals require `MODEL_ENDPOINT` and `MODEL_NAME`:

```bash
MODEL_ENDPOINT=http://127.0.0.1:18080/v1 \
MODEL_NAME=qwen-local \
python3 -m harness_py.eval --cases eval/real_model_cases.json
```

The current eval cases cover:

- local note search
- arithmetic tool use
- confirmation-gated reminder creation
- declined confirmation
- destructive action denial

## iOS Direction

This repository is not an iOS app yet. It is the harness core and evaluation environment.

The rough iOS mapping is:

- `ModelClient` -> local Qwen runtime adapter using `llama.cpp`, MLX Swift, or Core ML
- tools -> Swift wrappers around app-owned data and Apple frameworks
- `PolicyEngine` -> native permission checks and confirmation sheets
- `search_notes` -> app-owned notes, imported documents, or a local retrieval index
- `create_reminder` -> `EventKit` after user confirmation

See [docs/ios-integration.md](docs/ios-integration.md).

## Repository Layout

```text
harness_py/        Python harness implementation
src/               Node harness implementation
scripts/           llama.cpp setup, model download, endpoint probe
eval/              scripted and real-model evaluation cases
python_tests/      Python unit tests
test/              Node unit tests
docs/              evaluation and iOS integration notes
```

## Safety Notes

The harness is trying to stay close to least privilege:

- Unknown tools are rejected.
- Invalid arguments are rejected.
- Side-effect tools require confirmation.
- Destructive tools can be registered but denied by policy.
- The model does not execute arbitrary code.
- Tool results are compacted before returning to the model.

For public demos, keep the included tools app-local and avoid connecting private real-world data until the policy and confirmation UX are appropriate for your use case.

## Development

Run all local checks:

```bash
python3 -m unittest discover -s python_tests
python3 -m harness_py.eval
npm test
npm run lint
```

Python requires 3.12 or newer. Node requires 20 or newer.

## License

MIT. See [LICENSE](LICENSE).
