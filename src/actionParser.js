/**
 * @typedef {{ type: "final", message: string }} FinalAction
 * @typedef {{ type: "tool_call", tool: string, arguments: Record<string, unknown> }} ToolCallAction
 * @typedef {FinalAction | ToolCallAction} ModelAction
 */

export class ActionParseError extends Error {
  constructor(message, raw) {
    super(message);
    this.name = "ActionParseError";
    this.raw = raw;
  }
}

/**
 * Parses the model's structured output. The harness rejects prose around JSON;
 * repair retries happen outside this parser so invalid outputs are observable.
 *
 * @param {string} raw
 * @returns {ModelAction}
 */
export function parseModelAction(raw) {
  raw = normalizeJsonText(raw);
  let parsed;

  try {
    parsed = JSON.parse(raw);
  } catch (error) {
    throw new ActionParseError(`Model output is not valid JSON: ${error.message}`, raw);
  }

  if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
    throw new ActionParseError("Model output must be a JSON object.", raw);
  }

  if (parsed.type === "final") {
    if (typeof parsed.message !== "string" || parsed.message.trim() === "") {
      throw new ActionParseError("Final action requires a non-empty message.", raw);
    }
    return { type: "final", message: parsed.message };
  }

  if (parsed.type === "tool_call") {
    if (typeof parsed.tool !== "string" || parsed.tool.trim() === "") {
      throw new ActionParseError("Tool call requires a non-empty tool name.", raw);
    }
    if (!parsed.arguments || typeof parsed.arguments !== "object" || Array.isArray(parsed.arguments)) {
      throw new ActionParseError("Tool call requires an arguments object.", raw);
    }
    return { type: "tool_call", tool: parsed.tool, arguments: parsed.arguments };
  }

  throw new ActionParseError("Model output type must be final or tool_call.", raw);
}

/**
 * Accept a single markdown-fenced JSON object because small local models often
 * wrap otherwise valid JSON despite explicit instructions. Prose outside the
 * fence is still rejected.
 *
 * @param {string} raw
 */
export function normalizeJsonText(raw) {
  const stripped = raw.trim();
  if (!stripped.startsWith("```") || !stripped.endsWith("```")) {
    return stripped;
  }
  const lines = stripped.split(/\r?\n/);
  if (lines.length < 3) {
    return stripped;
  }
  const opener = lines[0].trim().toLowerCase();
  if (opener !== "```" && opener !== "```json") {
    return stripped;
  }
  if (lines.at(-1).trim() !== "```") {
    return stripped;
  }
  return lines.slice(1, -1).join("\n").trim();
}

/**
 * @param {unknown} value
 * @returns {value is Record<string, unknown>}
 */
export function isPlainObject(value) {
  return Boolean(value) && typeof value === "object" && !Array.isArray(value);
}
