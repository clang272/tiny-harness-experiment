import json
import time
from dataclasses import asdict
from typing import Any, Callable

from .model import ChatMessage, ModelClient
from .parser import ActionParseError, FinalAction, ToolCallAction, parse_model_action
from .policy import PolicyEngine
from .prompt import build_repair_prompt, build_system_prompt
from .registry import ToolRegistry, ToolResult


class Harness:
    def __init__(
        self,
        model: ModelClient,
        registry: ToolRegistry,
        policy: PolicyEngine,
        context: dict[str, Any],
        confirm: Callable[[dict[str, Any]], bool] | None = None,
        max_tool_turns: int = 3,
        max_repair_attempts: int = 1,
        max_tokens: int = 512,
        temperature: float = 0.1,
    ):
        self.model = model
        self.registry = registry
        self.policy = policy
        self.context = context
        self.confirm = confirm or (lambda _request: False)
        self.max_tool_turns = max_tool_turns
        self.max_repair_attempts = max_repair_attempts
        self.max_tokens = max_tokens
        self.temperature = temperature

    def run(self, user_input: str) -> dict[str, Any]:
        messages = [
            ChatMessage("system", build_system_prompt(self.registry.list())),
            ChatMessage("user", user_input),
        ]
        trace: list[dict[str, Any]] = []

        for turn in range(self.max_tool_turns + 1):
            action = self._generate_action(messages, trace)
            if isinstance(action, FinalAction):
                return {"final": action.message, "trace": trace, "messages": messages}

            if turn == self.max_tool_turns:
                return {"final": "I could not complete that within the local tool limit.", "trace": trace, "messages": messages}

            self._handle_tool_call(action, messages, trace)

        return {"final": "I could not complete that request.", "trace": trace, "messages": messages}

    def _generate_action(self, messages: list[ChatMessage], trace: list[dict[str, Any]]) -> FinalAction | ToolCallAction:
        last_error: Exception | None = None
        raw = ""
        for attempt in range(self.max_repair_attempts + 1):
            response = self.model.generate(messages, self.max_tokens, self.temperature)
            raw = response.text.strip()
            trace.append({"event": "model_output", "attempt": attempt, "raw": raw, "usage": response.usage})
            try:
                action = parse_model_action(raw)
                messages.append(ChatMessage("assistant", raw))
                return action
            except ActionParseError as error:
                last_error = error
                if attempt == self.max_repair_attempts:
                    break
                messages.append(ChatMessage("assistant", raw))
                messages.append(ChatMessage("user", build_repair_prompt(str(error), raw)))
        return FinalAction(type="final", message=f"I could not parse the local model output: {last_error or 'unknown parser error'}")

    def _handle_tool_call(
        self,
        action: ToolCallAction,
        messages: list[ChatMessage],
        trace: list[dict[str, Any]],
    ) -> None:
        tool = self.registry.get(action.tool)
        if tool is None:
            result = {"ok": False, "error": f"Unknown tool: {action.tool}"}
            messages.append(ChatMessage("tool", json.dumps({"tool": action.tool, "result": result})))
            trace.append({"event": "tool_error", "tool": action.tool, "error": result["error"]})
            return

        try:
            validated = self.registry.validate(action.tool, action.arguments)
        except Exception as error:
            details = getattr(error, "details", [])
            result = {"ok": False, "error": str(error), "details": details}
            messages.append(ChatMessage("tool", json.dumps({"tool": action.tool, "result": result})))
            trace.append({"event": "validation_error", "tool": action.tool, "error": str(error), "details": details})
            return

        decision = self.policy.decide(tool, validated)
        trace.append({"event": "policy", "tool": tool.name, "decision": decision.type, "reason": decision.reason})
        if decision.type == "deny":
            messages.append(ChatMessage("tool", json.dumps({"tool": action.tool, "result": {"ok": False, "error": decision.reason}})))
            return

        if decision.type == "confirm":
            approved = self.confirm({"tool": tool.name, "arguments": validated, "reason": decision.reason})
            trace.append({"event": "confirmation", "tool": tool.name, "approved": approved})
            if not approved:
                messages.append(ChatMessage("tool", json.dumps({"tool": action.tool, "result": {"ok": False, "error": "User declined confirmation."}})))
                return

        started = time.perf_counter()
        tool_result = tool.execute(validated, self.context)
        elapsed_ms = round((time.perf_counter() - started) * 1000)
        result = _compact_result(tool_result)
        trace.append({"event": "tool_result", "tool": tool.name, "elapsedMs": elapsed_ms, "result": result})
        messages.append(ChatMessage("tool", json.dumps({"tool": action.tool, "result": result})))


def _compact_result(result: ToolResult) -> dict[str, Any]:
    payload = asdict(result)
    serialized = json.dumps(payload)
    if len(serialized) <= 2000:
        return payload
    return {"ok": result.ok, "error": result.error, "result": {"truncated": True, "preview": serialized[:1800]}}
