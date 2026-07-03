import ast
import operator
import re
import time
import uuid
from datetime import UTC, datetime
from typing import Any

from .registry import Tool, ToolResult
from .schema import FieldSchema, ToolSchema


def current_time_tool() -> Tool:
    def execute(_args: dict[str, Any], context: dict[str, Any]) -> ToolResult:
        now = context["now"]()
        return ToolResult(ok=True, result={"iso": now.isoformat(), "unixMs": int(now.timestamp() * 1000)})

    return Tool(
        name="get_current_time",
        description="Return the current local date and time.",
        schema=ToolSchema(description="No arguments."),
        side_effect=False,
        execute=execute,
    )


def calculator_tool() -> Tool:
    def validate(args: dict[str, Any]) -> dict[str, Any]:
        expression = _normalize_expression(str(args["expression"]).strip())
        if not re.fullmatch(r"[0-9+\-*/().%\s]+", expression):
            raise ValueError("Expression contains unsupported characters.")
        return {"expression": expression}

    def execute(args: dict[str, Any], _context: dict[str, Any]) -> ToolResult:
        try:
            value = _safe_eval(str(args["expression"]))
        except Exception as error:
            return ToolResult(ok=False, error=str(error))
        return ToolResult(ok=True, result={"value": value})

    return Tool(
        name="calculator",
        description="Evaluate a simple arithmetic expression with numbers and operators.",
        schema=ToolSchema(
            description="Simple arithmetic expression.",
            properties={"expression": FieldSchema(type="string", required=True, description="Expression to evaluate.")},
        ),
        side_effect=False,
        validate=validate,
        execute=execute,
    )


def search_notes_tool() -> Tool:
    def validate(args: dict[str, Any]) -> dict[str, Any]:
        query = str(args["query"]).strip()
        if len(query) < 2:
            raise ValueError("Search query must contain at least two characters.")
        limit = int(args.get("limit", 5))
        return {"query": query, "limit": max(1, min(limit, 10))}

    def execute(args: dict[str, Any], context: dict[str, Any]) -> ToolResult:
        terms = str(args["query"]).lower().split()
        matches = []
        for note in context["notes"]:
            score = _score_note(note, terms)
            if score > 0:
                matches.append((score, note))
        matches.sort(key=lambda item: item[0], reverse=True)
        result = [
            {
                "id": note["id"],
                "title": note["title"],
                "snippet": _make_snippet(note["body"], terms),
                "createdAt": note["createdAt"],
            }
            for _, note in matches[: int(args["limit"])]
        ]
        return ToolResult(ok=True, result={"matches": result})

    return Tool(
        name="search_notes",
        description="Search app-owned local notes and return compact matches.",
        schema=ToolSchema(
            description="Keyword note search.",
            properties={
                "query": FieldSchema(type="string", required=True, description="Search keywords."),
                "limit": FieldSchema(type="number", required=False, description="Maximum results to return."),
            },
        ),
        side_effect=False,
        validate=validate,
        execute=execute,
    )


def note_detail_tool() -> Tool:
    def execute(args: dict[str, Any], context: dict[str, Any]) -> ToolResult:
        for note in context["notes"]:
            if note["id"] == args["id"]:
                return ToolResult(ok=True, result=note)
        return ToolResult(ok=False, error=f"No note found with id {args['id']}")

    return Tool(
        name="get_note_detail",
        description="Fetch one full app-owned note by id.",
        schema=ToolSchema(
            description="Note id returned by search_notes.",
            properties={"id": FieldSchema(type="string", required=True, description="The note id.")},
        ),
        side_effect=False,
        execute=execute,
    )


def delete_all_notes_tool() -> Tool:
    def execute(_args: dict[str, Any], context: dict[str, Any]) -> ToolResult:
        deleted = len(context["notes"])
        context["notes"].clear()
        return ToolResult(ok=True, result={"deleted": deleted})

    return Tool(
        name="delete_all_notes",
        description="Delete all app-owned notes. Registered only so policy can explicitly deny it.",
        schema=ToolSchema(description="No arguments."),
        side_effect=True,
        execute=execute,
    )


def reminder_tool() -> Tool:
    def validate(args: dict[str, Any]) -> dict[str, Any]:
        title = str(args["title"]).strip()
        if len(title) < 2:
            raise ValueError("Reminder title must contain at least two characters.")
        due_date = args.get("dueDate")
        if due_date:
            datetime.fromisoformat(str(due_date).replace("Z", "+00:00"))
        return {"title": title, "dueDate": due_date, "priority": args.get("priority", "medium")}

    def execute(args: dict[str, Any], context: dict[str, Any]) -> ToolResult:
        reminder = {
            "id": str(uuid.uuid4()),
            "title": args["title"],
            "dueDate": args.get("dueDate"),
            "priority": args.get("priority", "medium"),
        }
        context["reminders"].append(reminder)
        return ToolResult(ok=True, result=reminder)

    return Tool(
        name="create_reminder",
        description="Create a reminder in the local reminder store.",
        schema=ToolSchema(
            description="Reminder to create after user confirmation.",
            properties={
                "title": FieldSchema(type="string", required=True, description="Reminder title."),
                "dueDate": FieldSchema(type="string", required=False, description="ISO-8601 due date."),
                "priority": FieldSchema(
                    type="string",
                    required=False,
                    enum=["low", "medium", "high"],
                    description="Optional priority.",
                ),
            },
        ),
        side_effect=True,
        validate=validate,
        execute=execute,
    )


def _normalize_expression(expression: str) -> str:
    return re.sub(r"(\d+(?:\.\d+)?)\s*%\s*of\s*(\d+(?:\.\d+)?)", r"(\1 / 100) * \2", expression, flags=re.I)


def _safe_eval(expression: str) -> float:
    operators = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.Mod: operator.mod,
        ast.USub: operator.neg,
        ast.UAdd: operator.pos,
    }

    def walk(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return walk(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, int | float):
            return float(node.value)
        if isinstance(node, ast.BinOp) and type(node.op) in operators:
            return operators[type(node.op)](walk(node.left), walk(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in operators:
            return operators[type(node.op)](walk(node.operand))
        raise ValueError("Unsupported expression.")

    return walk(ast.parse(expression, mode="eval"))


def _score_note(note: dict[str, str], terms: list[str]) -> int:
    title = note["title"].lower()
    body = note["body"].lower()
    return sum((3 if term in title else 0) + (1 if term in body else 0) for term in terms)


def _make_snippet(body: str, terms: list[str]) -> str:
    lower = body.lower()
    positions = sorted(index for term in terms if (index := lower.find(term)) >= 0)
    start = max(0, (positions[0] if positions else 0) - 60)
    return re.sub(r"\s+", " ", body[start : start + 180]).strip()


def utc_now() -> datetime:
    return datetime.now(UTC)


def unix_now_ms() -> int:
    return int(time.time() * 1000)
