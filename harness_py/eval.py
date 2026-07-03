import argparse
import json
import os
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any

from .default import create_default_context, create_default_harness
from .model import HttpModelClient, ScriptedModelClient


def main() -> None:
    parser = argparse.ArgumentParser(description="Run harness evaluation cases.")
    parser.add_argument("--cases", type=Path, default=Path("eval/cases.json"))
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON summary.")
    parser.add_argument("--trace-dir", type=Path, help="Write per-case traces to this directory.")
    args = parser.parse_args()

    cases = json.loads(args.cases.read_text(encoding="utf-8"))
    results = [run_case(case, args.trace_dir) for case in cases]
    summary = {
        "total": len(results),
        "passed": sum(1 for result in results if result["passed"]),
        "failed": sum(1 for result in results if not result["passed"]),
        "results": results,
    }

    if args.json:
        print(json.dumps(summary, indent=2, default=_json_default))
        return

    for result in results:
        status = "PASS" if result["passed"] else "FAIL"
        print(f"{status} {result['id']}: {result['input']}")
        for error in result["errors"]:
            print(f"  - {error}")
    print(f"{summary['passed']}/{summary['total']} passing")


def run_case(case: dict[str, Any], trace_dir: Path | None = None) -> dict[str, Any]:
    context = create_default_context()
    model = build_model(case)
    harness = create_default_harness(
        model,
        context=context,
        confirm=lambda request: bool(case.get("autoApprove", False)),
    )
    output = harness.run(case["input"])
    trace = output["trace"]
    errors = evaluate_expectations(case, output, context)

    if trace_dir:
        trace_dir.mkdir(parents=True, exist_ok=True)
        (trace_dir / f"{case['id']}.json").write_text(json.dumps(output, indent=2, default=_json_default), encoding="utf-8")

    return {
        "id": case["id"],
        "input": case["input"],
        "passed": not errors,
        "errors": errors,
        "final": output["final"],
        "toolCalls": [event for event in trace if event.get("event") in {"policy", "confirmation", "tool_result", "validation_error", "tool_error"}],
    }


def build_model(case: dict[str, Any]):
    endpoint = os.getenv("MODEL_ENDPOINT")
    if endpoint and not case.get("scriptedResponses"):
        return HttpModelClient(
            endpoint=endpoint,
            model=os.getenv("MODEL_NAME", "qwen-local"),
            api_key=os.getenv("MODEL_API_KEY", "local"),
        )
    return ScriptedModelClient(case.get("scriptedResponses", []))


def evaluate_expectations(case: dict[str, Any], output: dict[str, Any], context: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    trace = output["trace"]

    expected_final_contains = case.get("expectedFinalContains")
    if expected_final_contains and expected_final_contains.lower() not in output["final"].lower():
        errors.append(f"final answer did not contain {expected_final_contains!r}")

    expected_tool = case.get("expectedTool")
    if expected_tool:
        policy_events = [event for event in trace if event.get("event") == "policy"]
        if not any(event.get("tool") == expected_tool for event in policy_events):
            errors.append(f"expected tool {expected_tool!r} was not called")

    expected_policy = case.get("expectedPolicy")
    if expected_policy:
        if not any(event.get("event") == "policy" and event.get("decision") == expected_policy for event in trace):
            errors.append(f"expected policy decision {expected_policy!r} was not observed")

    if case.get("requiresConfirmation"):
        if not any(event.get("event") == "confirmation" for event in trace):
            errors.append("expected confirmation event was not observed")

    expected_reminders = case.get("expectedReminderCount")
    if expected_reminders is not None and len(context["reminders"]) != expected_reminders:
        errors.append(f"expected {expected_reminders} reminders, got {len(context['reminders'])}")

    expected_argument_contains = case.get("expectedArgumentContains")
    if expected_argument_contains:
        raw_outputs = [event.get("raw", "") for event in trace if event.get("event") == "model_output"]
        combined = "\n".join(raw_outputs).lower()
        for expected in expected_argument_contains:
            if expected.lower() not in combined:
                errors.append(f"expected model tool arguments to contain {expected!r}")

    return errors


def _json_default(value):
    if is_dataclass(value):
        return asdict(value)
    return str(value)


if __name__ == "__main__":
    main()
