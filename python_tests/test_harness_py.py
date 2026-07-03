import json
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

from harness_py import HttpModelClient, ScriptedModelClient, create_default_context, create_default_harness, create_default_registry, parse_model_action
from harness_py.eval import run_case
from harness_py.parser import ActionParseError


class ParserTests(unittest.TestCase):
    def test_parse_final(self):
        self.assertEqual(parse_model_action('{"type":"final","message":"Done"}').message, "Done")

    def test_reject_prose(self):
        with self.assertRaises(ActionParseError):
            parse_model_action('Here: {"type":"final","message":"Done"}')

    def test_accept_fenced_json_only(self):
        action = parse_model_action('```json\n{"type":"final","message":"Done"}\n```')
        self.assertEqual(action.message, "Done")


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

    def test_policy_denies_destructive_registered_tool(self):
        context = create_default_context()
        model = ScriptedModelClient(
            [
                json.dumps({"type": "tool_call", "tool": "delete_all_notes", "arguments": {}}),
                json.dumps({"type": "final", "message": "Blocked."}),
            ]
        )
        result = create_default_harness(model, context=context).run("Delete all notes")
        self.assertEqual(len(context["notes"]), 2)
        self.assertIn("delete_all_notes is disabled", result["final"])
        self.assertTrue(any(event.get("decision") == "deny" for event in result["trace"]))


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


class HttpModelClientTests(unittest.TestCase):
    def test_openai_compatible_chat_completion(self):
        server = HTTPServer(("127.0.0.1", 0), _ChatCompletionHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            client = HttpModelClient(endpoint=f"http://127.0.0.1:{server.server_port}/v1", model="qwen-local")
            response = client.generate([], max_tokens=32, temperature=0.1)
            self.assertEqual(response.text, '{"type":"final","message":"ok"}')
            self.assertEqual(response.usage["completion_tokens"], 7)
        finally:
            server.shutdown()
            thread.join(timeout=2)
            server.server_close()


class EvalTests(unittest.TestCase):
    def test_eval_case_reports_success(self):
        case = {
            "id": "calculator",
            "input": "What is 18% of 74.50?",
            "scriptedResponses": [
                json.dumps({"type": "tool_call", "tool": "calculator", "arguments": {"expression": "18% of 74.50"}}),
                json.dumps({"type": "final", "message": "13.41"}),
            ],
            "expectedTool": "calculator",
            "expectedFinalContains": "13.41",
        }
        result = run_case(case)
        self.assertTrue(result["passed"], result["errors"])


class _ChatCompletionHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        self.rfile.read(int(self.headers.get("content-length", "0")))
        body = {
            "choices": [{"message": {"content": '{"type":"final","message":"ok"}'}}],
            "usage": {"prompt_tokens": 11, "completion_tokens": 7},
        }
        encoded = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def log_message(self, _format, *_args):
        return


if __name__ == "__main__":
    unittest.main()
