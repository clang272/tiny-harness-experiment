import { ActionParseError, parseModelAction } from "./actionParser.js";
import { buildRepairPrompt, buildSystemPrompt } from "./prompt.js";

export class Harness {
  /**
   * @param {{
   *   model: import("./model/ModelClient.js").ModelClient,
   *   registry: import("./registry.js").ToolRegistry,
   *   policy: import("./policy.js").PolicyEngine,
   *   context: import("./types.js").HarnessContext,
   *   confirm?: (request: { tool: string, arguments: Record<string, unknown>, reason: string }) => Promise<boolean> | boolean,
   *   maxToolTurns?: number,
   *   maxRepairAttempts?: number,
   *   maxTokens?: number,
   *   temperature?: number
   * }} config
   */
  constructor(config) {
    this.model = config.model;
    this.registry = config.registry;
    this.policy = config.policy;
    this.context = config.context;
    this.confirm = config.confirm ?? (() => false);
    this.maxToolTurns = config.maxToolTurns ?? 3;
    this.maxRepairAttempts = config.maxRepairAttempts ?? 1;
    this.maxTokens = config.maxTokens ?? 512;
    this.temperature = config.temperature ?? 0.1;
  }

  /** @param {string} userInput */
  async run(userInput) {
    const messages = [
      { role: "system", content: buildSystemPrompt(this.registry.list()) },
      { role: "user", content: userInput }
    ];
    const trace = [];

    for (let turn = 0; turn <= this.maxToolTurns; turn += 1) {
      const action = await this.generateAction(messages, trace);

      if (action.type === "final") {
        return { final: action.message, trace, messages };
      }

      if (turn === this.maxToolTurns) {
        return {
          final: "I could not complete that within the local tool limit.",
          trace,
          messages
        };
      }

      const tool = this.registry.get(action.tool);
      if (!tool) {
        const result = { ok: false, error: `Unknown tool: ${action.tool}` };
        appendToolFeedback(messages, action.tool, result);
        trace.push({ event: "tool_error", tool: action.tool, error: result.error });
        continue;
      }

      let validated;
      try {
        validated = this.registry.validate(action.tool, action.arguments);
      } catch (error) {
        const result = { ok: false, error: error.message, details: error.details ?? [] };
        appendToolFeedback(messages, action.tool, result);
        trace.push({ event: "validation_error", tool: action.tool, error: result.error, details: result.details });
        continue;
      }

      const terminal = await this.handleValidatedTool(tool, action, validated, messages, trace);
      if (terminal) {
        return { final: terminal, trace, messages };
      }
    }

    return { final: "I could not complete that request.", trace, messages };
  }

  async handleValidatedTool(tool, action, validated, messages, trace) {
    const decision = this.policy.decide(tool, validated);
    trace.push({ event: "policy", tool: tool.name, decision: decision.type, reason: decision.reason });

    if (decision.type === "deny") {
      const result = { ok: false, error: decision.reason };
      appendToolFeedback(messages, action.tool, result);
      return `I can't perform that action because ${decision.reason}`;
    }

    if (decision.type === "confirm") {
      const approved = await this.confirm({ tool: tool.name, arguments: validated, reason: decision.reason });
      trace.push({ event: "confirmation", tool: tool.name, approved });
      if (!approved) {
        const result = { ok: false, error: "User declined confirmation." };
        appendToolFeedback(messages, action.tool, result);
        return null;
      }
    }

    const started = performance.now();
    const result = await tool.execute(validated, this.context);
    const elapsedMs = Math.round(performance.now() - started);
    const compact = compactResult(result);
    trace.push({ event: "tool_result", tool: tool.name, elapsedMs, result: compact });
    appendToolFeedback(messages, action.tool, compact);
    return null;
  }

  /**
   * @param {import("./model/ModelClient.js").ChatMessage[]} messages
   * @param {unknown[]} trace
   */
  async generateAction(messages, trace) {
    let lastError = null;
    let raw = "";

    for (let attempt = 0; attempt <= this.maxRepairAttempts; attempt += 1) {
      const response = await this.model.generate({
        messages,
        maxTokens: this.maxTokens,
        temperature: this.temperature
      });
      raw = response.text.trim();
      trace.push({ event: "model_output", attempt, raw, usage: response.usage });

      try {
        const action = parseModelAction(raw);
        messages.push({ role: "assistant", content: raw });
        return action;
      } catch (error) {
        lastError = error;
        if (!(error instanceof ActionParseError) || attempt === this.maxRepairAttempts) {
          break;
        }
        messages.push({ role: "assistant", content: raw });
        messages.push({ role: "user", content: buildRepairPrompt(error.message, raw) });
      }
    }

    return {
      type: "final",
      message: `I could not parse the local model output: ${lastError?.message ?? "unknown parser error"}`
    };
  }
}

function compactResult(result) {
  const serialized = JSON.stringify(result);
  if (serialized.length <= 2000) {
    return result;
  }
  return {
    ok: result.ok,
    error: result.error,
    result: {
      truncated: true,
      preview: serialized.slice(0, 1800)
    }
  };
}

function appendToolFeedback(messages, tool, result) {
  messages.push({
    role: "user",
    content: [
      `Tool result for ${tool}:`,
      JSON.stringify({ ok: result.ok, result: result.result, error: result.error }),
      'Return exactly one JSON object now. Use {"type":"final","message":"..."} unless another tool is strictly required.'
    ].join("\n")
  });
}
