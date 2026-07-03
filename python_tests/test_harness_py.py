import json
import unittest

from harness_py import ScriptedModelClient, create_default_context, create_default_harness, create_default_registry, parse_model_action
from harness_py.parser import ActionParseError


class ParserTests(unittest.TestCase):
    def test_parse_final(self):
        self.assertEqual(parse_model_action('{"type":"final","message":"Done"}').message, "Done")

    def test_reject_prose(self):
        with self.assertRaises(ActionParseError):
            parse_model_action('Here: {"type":"final","message":"Done"}')


class HarnessTests(unittest.TestCase):
    def test_read_only_tool_loop(self):
        model = ScriptedModelClient(
            [
                json.dumps({"type": "tool_call", "tool": "search_notes", "arguments": {"query": "flight receipt", "limit": 2}}),
                json.dumps({"type": "final", "message": "Found the flight receipt note."}),
            ]
        )
        result = create_default_harness(model).run("Find my flight receipt")
        self.assertEqual(result["final"], "Found the flight receipt note.")
        self.assertTrue(any(event["event"] == "tool_result" and event["tool"] == "search_notes" for event in result["trace"]))

    def test_confirmation_for_side_effect(self):
        context = create_default_context()
        model = ScriptedModelClient(
            [
                json.dumps(
                    {
                        "type": "tool_call",
                        "tool": "create_reminder",
                        "arguments": {"title": "Call Alex", "dueDate": "2026-07-04T09:00:00Z", "priority": "high"},
                    }
                ),
                json.dumps({"type": "final", "message": "Reminder created."}),
            ]
        )
        result = create_default_harness(model, context=context, confirm=lambda _request: True).run("Remind me")
        self.assertEqual(result["final"], "Reminder created.")
        self.assertEqual(context["reminders"][0]["title"], "Call Alex")

    def test_declined_side_effect_does_not_execute(self):
        context = create_default_context()
        model = ScriptedModelClient(
            [
                json.dumps({"type": "tool_call", "tool": "create_reminder", "arguments": {"title": "Call Alex"}}),
                json.dumps({"type": "final", "message": "I did not create the reminder."}),
            ]
        )
        create_default_harness(model, context=context, confirm=lambda _request: False).run("Remind me")
        self.assertEqual(context["reminders"], [])


class ToolTests(unittest.TestCase):
    def test_calculator_percentage(self):
        registry = create_default_registry()
        args = registry.validate("calculator", {"expression": "18% of 74.50"})
        result = registry.get("calculator").execute(args, create_default_context())
        self.assertEqual(result.result["value"], 13.41)

    def test_search_notes(self):
        registry = create_default_registry()
        args = registry.validate("search_notes", {"query": "gym code"})
        result = registry.get("search_notes").execute(args, create_default_context())
        self.assertEqual(result.result["matches"][0]["id"], "note_gym_code")


if __name__ == "__main__":
    unittest.main()
