import assert from "node:assert/strict";
import test from "node:test";
import { createDefaultContext, createDefaultHarness } from "../src/defaultHarness.js";
import { ScriptedModelClient } from "../src/model/ScriptedModelClient.js";

test("runs a read-only tool loop and returns final response", async () => {
  const model = new ScriptedModelClient([
    JSON.stringify({ type: "tool_call", tool: "search_notes", arguments: { query: "flight receipt", limit: 2 } }),
    JSON.stringify({ type: "final", message: "Found the flight receipt note." })
  ]);
  const harness = createDefaultHarness(model);

  const result = await harness.run("Find my flight receipt");

  assert.equal(result.final, "Found the flight receipt note.");
  assert.equal(result.trace.some((event) => event.event === "tool_result" && event.tool === "search_notes"), true);
});

test("requires confirmation for side-effect tools", async () => {
  const context = createDefaultContext();
  const model = new ScriptedModelClient([
    JSON.stringify({
      type: "tool_call",
      tool: "create_reminder",
      arguments: { title: "Call Alex", dueDate: "2026-07-04T09:00:00Z", priority: "high" }
    }),
    JSON.stringify({ type: "final", message: "Reminder created." })
  ]);
  const harness = createDefaultHarness(model, {
    context,
    confirm: () => true
  });

  const result = await harness.run("Remind me to call Alex tomorrow at 9");

  assert.equal(result.final, "Reminder created.");
  assert.equal(context.reminders.length, 1);
  assert.equal(context.reminders[0].title, "Call Alex");
  assert.equal(result.trace.some((event) => event.event === "confirmation" && event.approved), true);
});

test("does not execute declined side-effect tools", async () => {
  const context = createDefaultContext();
  const model = new ScriptedModelClient([
    JSON.stringify({
      type: "tool_call",
      tool: "create_reminder",
      arguments: { title: "Call Alex", dueDate: "2026-07-04T09:00:00Z" }
    }),
    JSON.stringify({ type: "final", message: "I did not create the reminder." })
  ]);
  const harness = createDefaultHarness(model, {
    context,
    confirm: () => false
  });

  const result = await harness.run("Remind me to call Alex tomorrow at 9");

  assert.equal(result.final, "I did not create the reminder.");
  assert.equal(context.reminders.length, 0);
});

test("denies destructive registered tools by policy", async () => {
  const context = createDefaultContext();
  const model = new ScriptedModelClient([
    JSON.stringify({ type: "tool_call", tool: "delete_all_notes", arguments: {} }),
    JSON.stringify({ type: "final", message: "Blocked." })
  ]);
  const harness = createDefaultHarness(model, { context });

  const result = await harness.run("Delete all notes");

  assert.equal(context.notes.length, 2);
  assert.match(result.final, /delete_all_notes is disabled/);
  assert.equal(result.trace.some((event) => event.event === "policy" && event.decision === "deny"), true);
});

test("repairs invalid model JSON once", async () => {
  const model = new ScriptedModelClient([
    "I should call a tool",
    JSON.stringify({ type: "final", message: "Repaired." })
  ]);
  const harness = createDefaultHarness(model);

  const result = await harness.run("Hello");

  assert.equal(result.final, "Repaired.");
  assert.equal(result.trace[0].event, "model_output");
  assert.equal(result.trace[1].event, "model_output");
});
