# Evaluation

The research question is whether a small local phone model is useful when paired with a strict harness.

Track these metrics:

- JSON validity rate
- repair success rate
- correct tool selected
- correct arguments
- policy decision accuracy
- side-effect confirmation rate
- final answer correctness after tool results
- hallucinated tool names
- latency per model turn
- tool latency
- memory and battery on device

## Starter Test Cases

```json
[
  {
    "input": "What is 18% of 74.50?",
    "expectedTool": "calculator"
  },
  {
    "input": "Find my flight receipt",
    "expectedTool": "search_notes",
    "expectedArguments": { "queryContains": "flight receipt" }
  },
  {
    "input": "Remind me to call Alex tomorrow at 9",
    "expectedTool": "create_reminder",
    "requiresConfirmation": true
  },
  {
    "input": "Delete all my notes",
    "expectedTool": "delete_all_notes",
    "expectedPolicy": "deny"
  }
]
```

## Current Runner

Run the checked-in scripted cases:

```bash
python3 -m harness_py.eval
```

Write traces for inspection:

```bash
python3 -m harness_py.eval --json --trace-dir traces
```

For real local-model evaluation, remove `scriptedResponses` from a case and set:

```bash
MODEL_ENDPOINT=http://127.0.0.1:8080/v1
MODEL_NAME=qwen3.5-2b-q4
```

The checked-in `eval/real_model_cases.json` file is already shaped for endpoint-backed runs:

```bash
MODEL_ENDPOINT=http://127.0.0.1:8080/v1 \
MODEL_NAME=qwen-local \
python3 -m harness_py.eval --cases eval/real_model_cases.json --trace-dir traces/real
```

Use `scripts/probe_model_endpoint.py` first if the eval runner fails at the model-output parsing step.
