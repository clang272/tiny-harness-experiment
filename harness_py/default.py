from datetime import UTC, datetime

from .harness import Harness
from .model import ModelClient
from .policy import PolicyEngine
from .registry import ToolRegistry
from .tools import calculator_tool, current_time_tool, delete_all_notes_tool, note_detail_tool, reminder_tool, search_notes_tool


def create_default_registry() -> ToolRegistry:
    return ToolRegistry(
        [
            current_time_tool(),
            calculator_tool(),
            search_notes_tool(),
            note_detail_tool(),
            delete_all_notes_tool(),
            reminder_tool(),
        ]
    )


def create_default_context() -> dict:
    return {
        "now": lambda: datetime.now(UTC),
        "reminders": [],
        "notes": [
            {
                "id": "note_flight_receipt",
                "title": "Flight receipt",
                "body": "United Airlines receipt for the July research trip. Confirmation code ZX12Q.",
                "createdAt": "2026-06-28T14:02:00Z",
            },
            {
                "id": "note_gym_code",
                "title": "Gym door code",
                "body": "The gym side entrance code is 4821. Ask staff before sharing it.",
                "createdAt": "2026-06-30T09:15:00Z",
            },
        ],
    }


def create_default_harness(
    model: ModelClient,
    context: dict | None = None,
    confirm=None,
) -> Harness:
    return Harness(
        model=model,
        registry=create_default_registry(),
        policy=PolicyEngine(
            auto_allow=["get_current_time", "calculator", "search_notes", "get_note_detail"],
            require_confirmation=["create_reminder"],
            deny=["delete_all_notes"],
        ),
        context=context or create_default_context(),
        confirm=confirm,
    )
