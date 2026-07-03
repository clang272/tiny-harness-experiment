import { randomUUID } from "node:crypto";

export function createReminderTool() {
  return {
    name: "create_reminder",
    description: "Create a reminder in the local reminder store.",
    sideEffect: true,
    schema: {
      description: "Reminder to create after user confirmation.",
      properties: {
        title: { type: "string", required: true, description: "Reminder title." },
        dueDate: { type: "string", required: false, description: "ISO-8601 due date, if known." },
        priority: { type: "string", required: false, enum: ["low", "medium", "high"], description: "Optional priority." }
      }
    },
    validate(args) {
      const title = String(args.title).trim();
      if (title.length < 2) {
        throw new Error("Reminder title must contain at least two characters.");
      }
      if (args.dueDate !== undefined && Number.isNaN(Date.parse(String(args.dueDate)))) {
        throw new Error("dueDate must be a parseable ISO-8601 date.");
      }
      return {
        title,
        dueDate: args.dueDate ?? null,
        priority: args.priority ?? "medium"
      };
    },
    execute(args, context) {
      const reminder = {
        id: randomUUID(),
        title: String(args.title),
        dueDate: args.dueDate ? String(args.dueDate) : null,
        priority: String(args.priority ?? "medium")
      };
      context.reminders.push(reminder);
      return { ok: true, result: reminder };
    }
  };
}
