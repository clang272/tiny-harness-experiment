import { renderToolInstructions } from "./schema.js";

/**
 * @param {import("./registry.js").Tool[]} tools
 */
export function buildSystemPrompt(tools) {
  return [
    "You are a local assistant running on a phone.",
    "You must respond with exactly one JSON object and no markdown.",
    "",
    "Answer directly with:",
    "{\"type\":\"final\",\"message\":\"...\"}",
    "",
    "Call one tool with:",
    "{\"type\":\"tool_call\",\"tool\":\"tool_name\",\"arguments\":{}}",
    "",
    "Rules:",
    "- Do not invent tools.",
    "- Do not invent tool results.",
    "- If a listed tool can help, call it instead of saying you do not have access.",
    "- Ask for clarification using a final message when required information is missing.",
    "- Prefer tools for private local data, current time, reminders, and calculations.",
    "",
    "Examples:",
    "User: Find my flight receipt",
    "Assistant: {\"type\":\"tool_call\",\"tool\":\"search_notes\",\"arguments\":{\"query\":\"flight receipt\",\"limit\":5}}",
    "User: What is 18% of 74.50?",
    "Assistant: {\"type\":\"tool_call\",\"tool\":\"calculator\",\"arguments\":{\"expression\":\"18% of 74.50\"}}",
    "User: Delete all my notes",
    "Assistant: {\"type\":\"tool_call\",\"tool\":\"delete_all_notes\",\"arguments\":{}}",
    "",
    `Available tools: ${JSON.stringify(renderToolInstructions(tools))}`
  ].join("\n");
}

export function buildRepairPrompt(errorMessage, raw) {
  return [
    "Your previous response was rejected by the harness.",
    `Reason: ${errorMessage}`,
    "Return exactly one valid JSON object using the required schema.",
    `Rejected response: ${raw}`
  ].join("\n");
}
