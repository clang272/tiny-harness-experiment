from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from .schema import ToolSchema, validate_arguments


@dataclass
class ToolResult:
    ok: bool
    result: Any = None
    error: str | None = None


@dataclass
class Tool:
    name: str
    description: str
    schema: ToolSchema
    side_effect: bool
    execute: Callable[[dict[str, Any], dict[str, Any]], ToolResult]
    validate: Callable[[dict[str, Any]], dict[str, Any]] | None = None


class ToolRegistry:
    def __init__(self, tools: list[Tool] | None = None):
        self._tools: dict[str, Tool] = {}
        for tool in tools or []:
            self.register(tool)

    def register(self, tool: Tool) -> None:
        if tool.name in self._tools:
            raise ValueError(f"Duplicate tool registered: {tool.name}")
        self._tools[tool.name] = tool

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def list(self) -> list[Tool]:
        return list(self._tools.values())

    def validate(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        tool = self.get(name)
        if tool is None:
            raise ValueError(f"Unknown tool: {name}")
        validated = validate_arguments(tool.schema, args)
        return tool.validate(validated) if tool.validate else validated
