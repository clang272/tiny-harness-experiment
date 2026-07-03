import argparse
import json

from .default import create_default_harness
from .model import ScriptedModelClient


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("prompt", nargs="*", default=["Find", "my", "flight", "receipt"])
    parser.add_argument("--debug", action="store_true")
    args = parser.parse_args()

    model = ScriptedModelClient(
        [
            json.dumps({"type": "tool_call", "tool": "search_notes", "arguments": {"query": "flight receipt", "limit": 3}}),
            json.dumps({"type": "final", "message": "I found the flight receipt note with confirmation code ZX12Q."}),
        ]
    )
    harness = create_default_harness(model)
    result = harness.run(" ".join(args.prompt))
    print(result["final"])
    if args.debug:
        print(json.dumps(result["trace"], indent=2))


if __name__ == "__main__":
    main()
