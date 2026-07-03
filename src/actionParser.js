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
 * @param {unknown} value
 * @returns {value is Record<string, unknown>}
 */
export function isPlainObject(value) {
  return Boolean(value) && typeof value === "object" && !Array.isArray(value);
}
