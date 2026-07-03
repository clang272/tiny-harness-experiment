import { Harness } from "./harness.js";
import { PolicyEngine } from "./policy.js";
import { ToolRegistry } from "./registry.js";
import { createCalculatorTool } from "./tools/calculator.js";
import { createCurrentTimeTool } from "./tools/currentTime.js";
import { createDeleteAllNotesTool, createGetNoteDetailTool, createSearchNotesTool } from "./tools/notes.js";
import { createReminderTool } from "./tools/reminders.js";

export function createDefaultRegistry() {
  return new ToolRegistry([
    createCurrentTimeTool(),
    createCalculatorTool(),
    createSearchNotesTool(),
    createGetNoteDetailTool(),
    createDeleteAllNotesTool(),
    createReminderTool()
  ]);
}

export function createDefaultContext() {
  return {
    now: () => new Date(),
    reminders: [],
    notes: [
      {
        id: "note_flight_receipt",
        title: "Flight receipt",
        body: "United Airlines receipt for the July research trip. Confirmation code ZX12Q.",
        createdAt: "2026-06-28T14:02:00Z"
      },
      {
        id: "note_gym_code",
        title: "Gym door code",
        body: "The gym side entrance code is 4821. Ask staff before sharing it.",
        createdAt: "2026-06-30T09:15:00Z"
      }
    ]
  };
}

/**
 * @param {import("./model/ModelClient.js").ModelClient} model
 * @param {Partial<ConstructorParameters<typeof Harness>[0]>} options
 */
export function createDefaultHarness(model, options = {}) {
  const registry = options.registry ?? createDefaultRegistry();
  return new Harness({
    model,
    registry,
    policy: options.policy ?? new PolicyEngine({
      autoAllow: ["get_current_time", "calculator", "search_notes", "get_note_detail"],
      requireConfirmation: ["create_reminder"],
      deny: ["delete_all_notes"]
    }),
    context: options.context ?? createDefaultContext(),
    confirm: options.confirm,
    maxToolTurns: options.maxToolTurns,
    maxRepairAttempts: options.maxRepairAttempts,
    maxTokens: options.maxTokens,
    temperature: options.temperature
  });
}
