import assert from "node:assert/strict";
import test from "node:test";
import { createDefaultContext, createDefaultRegistry } from "../src/defaultHarness.js";

test("calculator handles percentage-of phrasing", async () => {
  const registry = createDefaultRegistry();
  const tool = registry.get("calculator");
  const args = registry.validate("calculator", { expression: "18% of 74.50" });
  const result = await tool.execute(args, createDefaultContext());

  assert.equal(result.ok, true);
  assert.equal(result.result.value, 13.41);
});

test("search_notes returns compact local matches", async () => {
  const registry = createDefaultRegistry();
  const tool = registry.get("search_notes");
  const args = registry.validate("search_notes", { query: "gym code" });
  const result = await tool.execute(args, createDefaultContext());

  assert.equal(result.ok, true);
  assert.equal(result.result.matches[0].id, "note_gym_code");
  assert.match(result.result.matches[0].snippet, /4821/);
});

test("tool schema rejects unknown arguments", () => {
  const registry = createDefaultRegistry();
  assert.throws(() => registry.validate("search_notes", { query: "gym", unsafe: true }), /validation/i);
});
