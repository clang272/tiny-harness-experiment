#!/usr/bin/env bash
set -euo pipefail

MODEL_PATH="${MODEL_PATH:-models/Qwen3.5-2B-Q4_K_M.gguf}"
SERVER="${LLAMA_SERVER:-runtime/bin/llama-server}"
HOST="${HOST:-127.0.0.1}"
PORT="${PORT:-8080}"
CTX="${CTX:-2048}"
GPU_LAYERS="${GPU_LAYERS:-0}"

if [[ ! -x "$SERVER" ]]; then
  echo "Missing llama-server at $SERVER. Run: python3 scripts/setup_llama_cpp.py" >&2
  exit 1
fi

if [[ ! -f "$MODEL_PATH" ]]; then
  echo "Missing model at $MODEL_PATH. Run: python3 scripts/download_qwen_gguf.py" >&2
  exit 1
fi

exec "$SERVER" -m "$MODEL_PATH" --host "$HOST" --port "$PORT" -c "$CTX" -ngl "$GPU_LAYERS"
