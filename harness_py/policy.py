from dataclasses import dataclass
from typing import Literal

from .registry import Tool


@dataclass(frozen=True)
class PolicyDecision:
    type: Literal["allow", "confirm", "deny"]
    reason: str


class PolicyEngine:
    def __init__(
        self,
        auto_allow: list[str] | None = None,
        require_confirmation: list[str] | None = None,
        deny: list[str] | None = None,
    ):
        self.auto_allow = set(auto_allow or [])
        self.require_confirmation = set(require_confirmation or [])
        self.deny = set(deny or [])

    def decide(self, tool: Tool, _args: dict) -> PolicyDecision:
        if tool.name in self.deny:
            return PolicyDecision("deny", f"{tool.name} is disabled by policy.")
        if tool.name in self.require_confirmation or tool.side_effect:
            return PolicyDecision("confirm", f"{tool.name} requires user confirmation.")
        if tool.name in self.auto_allow or not tool.side_effect:
            return PolicyDecision("allow", f"{tool.name} is read-only or explicitly allowed.")
        return PolicyDecision("confirm", f"{tool.name} is not explicitly allowed.")
