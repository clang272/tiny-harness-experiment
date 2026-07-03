import assert from "node:assert/strict";
import test from "node:test";
import { ActionParseError, parseModelAction } from "../src/actionParser.js";

test("parses final action", () => {
  assert.deepEqual(parseModelAction('{"type":"final","message":"Done"}'), {
    type: "final",
    message: "Done"
  });
});

test("parses tool call action", () => {
  assert.deepEqual(parseModelAction('{"type":"tool_call","tool":"calculator","arguments":{"expression":"2+2"}}'), {
    type: "tool_call",
    tool: "calculator",
    arguments: { expression: "2+2" }
  });
});

test("rejects prose around JSON", () => {
  assert.throws(() => parseModelAction('Here: {"type":"final","message":"Done"}'), ActionParseError);
});

test("accepts a single fenced JSON object", () => {
  assert.deepEqual(parseModelAction('```json\n{"type":"final","message":"Done"}\n```'), {
    type: "final",
    message: "Done"
  });
});
