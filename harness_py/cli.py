import argparse
import json
import os
from dataclasses import asdict, is_dataclass
from pathlib import Path

from .default import create_default_harness
from .model import HttpModelClient, ScriptedModelClient


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("prompt", nargs="*", default=["Find", "my", "flight", "receipt"])
    parser.add_argument("--debug", action="store_true")
    parser.add_argument("--trace-json", type=Path, help="Write full trace and messages to this JSON file.")
    parser.add_argument("--yes", action="store_true", help="Auto-approve confirmation-gated tools.")
    args = parser.parse_args()

    endpoint = os.getenv("MODEL_ENDPOINT")
    if endpoint:
        model = HttpModelClient(
            endpoint=endpoint,
            model=os.getenv("MODEL_NAME", "qwen-local"),
            api_key=os.getenv("MODEL_API_KEY", "local"),
        )
    else:
        model = ScriptedModelClient(
            [
                json.dumps({"type": "tool_call", "tool": "search_notes", "arguments": {"query": "flight receipt", "limit": 3}}),
                json.dumps({"type": "final", "message": "I found the flight receipt note with confirmation code ZX12Q."}),
            ]
        )
    harness = create_default_harness(model, confirm=_confirm if not args.yes else lambda _request: True)
    result = harness.run(" ".join(args.prompt))
    print(result["final"])
    if args.debug:
        print(json.dumps(result["trace"], indent=2, default=_json_default))
    if args.trace_json:
        args.trace_json.write_text(json.dumps(result, indent=2, default=_json_default), encoding="utf-8")


def _confirm(request: dict) -> bool:
    answer = input(f"{request['tool']} requires confirmation: {json.dumps(request['arguments'])}. Approve? [y/N] ")
    return answer.strip().lower() == "y"


def _json_default(value):
    if is_dataclass(value):
        return asdict(value)
    return str(value)


if __name__ == "__main__":
    main()
