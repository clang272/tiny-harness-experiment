import json
from dataclasses import dataclass
from typing import Any, Literal


class ActionParseError(ValueError):
    def __init__(self, message: str, raw: str):
        super().__init__(message)
        self.raw = raw


@dataclass(frozen=True)
class FinalAction:
    type: Literal["final"]
    message: str


@dataclass(frozen=True)
class ToolCallAction:
    type: Literal["tool_call"]
    tool: str
    arguments: dict[str, Any]


ModelAction = FinalAction | ToolCallAction


def parse_model_action(raw: str) -> ModelAction:
    raw = normalize_json_text(raw)
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as error:
        raise ActionParseError(f"Model output is not valid JSON: {error.msg}", raw) from error

    if not isinstance(parsed, dict):
        raise ActionParseError("Model output must be a JSON object.", raw)

    if parsed.get("type") == "final":
        message = parsed.get("message")
        if not isinstance(message, str) or not message.strip():
            raise ActionParseError("Final action requires a non-empty message.", raw)
        return FinalAction(type="final", message=message)

    if parsed.get("type") == "tool_call":
        tool = parsed.get("tool")
        arguments = parsed.get("arguments")
        if not isinstance(tool, str) or not tool.strip():
            raise ActionParseError("Tool call requires a non-empty tool name.", raw)
        if not isinstance(arguments, dict):
            raise ActionParseError("Tool call requires an arguments object.", raw)
        return ToolCallAction(type="tool_call", tool=tool, arguments=arguments)

    raise ActionParseError("Model output type must be final or tool_call.", raw)


def normalize_json_text(raw: str) -> str:
    stripped = raw.strip()
    if not stripped.startswith("```") or not stripped.endswith("```"):
        return stripped

    lines = stripped.splitlines()
    if len(lines) < 3:
        return stripped
    opener = lines[0].strip().lower()
    if opener not in {"```", "```json"}:
        return stripped
    if lines[-1].strip() != "```":
        return stripped
    return "\n".join(lines[1:-1]).strip()
