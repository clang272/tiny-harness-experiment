#!/usr/bin/env python3
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from harness_py.model import ChatMessage, HttpModelClient  # noqa: E402
from harness_py.parser import parse_model_action  # noqa: E402
from harness_py.prompt import build_system_prompt  # noqa: E402
from harness_py.default import create_default_registry  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Probe an OpenAI-compatible model endpoint for harness JSON output.")
    parser.add_argument("--endpoint", default="http://127.0.0.1:8080/v1")
    parser.add_argument("--model", default="qwen-local")
    parser.add_argument("--api-key", default="local")
    parser.add_argument("--prompt", default="Find my flight receipt")
    parser.add_argument("--max-tokens", type=int, default=256)
    parser.add_argument("--temperature", type=float, default=0.1)
    parser.add_argument("--no-json-mode", action="store_true")
    args = parser.parse_args()

    registry = create_default_registry()
    client = HttpModelClient(endpoint=args.endpoint, model=args.model, api_key=args.api_key, json_mode=not args.no_json_mode)
    response = client.generate(
        [
            ChatMessage("system", build_system_prompt(registry.list())),
            ChatMessage("user", args.prompt),
        ],
        max_tokens=args.max_tokens,
        temperature=args.temperature,
    )
    print(response.text)
    action = parse_model_action(response.text.strip())
    print(json.dumps({"parsedType": action.type, "usage": response.usage}, indent=2))


if __name__ == "__main__":
    main()
