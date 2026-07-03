import { validateArguments } from "./schema.js";

/**
 * @typedef {{ ok: boolean, result?: unknown, error?: string }} ToolResult
 * @typedef {{
 *   name: string,
 *   description: string,
 *   schema: import("./schema.js").ToolSchema,
 *   sideEffect: boolean,
 *   validate?: (args: Record<string, unknown>) => Record<string, unknown>,
 *   execute: (args: Record<string, unknown>, context: import("./types.js").HarnessContext) => Promise<ToolResult> | ToolResult
 * }} Tool
 */

export class ToolRegistry {
  /** @param {Tool[]} tools */
  constructor(tools = []) {
    this.tools = new Map();
    for (const tool of tools) {
      this.register(tool);
    }
  }

  /** @param {Tool} tool */
  register(tool) {
    if (this.tools.has(tool.name)) {
      throw new Error(`Duplicate tool registered: ${tool.name}`);
    }
    this.tools.set(tool.name, tool);
  }

  /** @param {string} name */
  get(name) {
    return this.tools.get(name);
  }

  list() {
    return Array.from(this.tools.values());
  }

  /**
   * @param {string} name
   * @param {Record<string, unknown>} args
   */
  validate(name, args) {
    const tool = this.get(name);
    if (!tool) {
      throw new Error(`Unknown tool: ${name}`);
    }
    const validated = validateArguments(tool.schema, args);
    return tool.validate ? tool.validate(validated) : validated;
  }
}
