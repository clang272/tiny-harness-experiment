#!/usr/bin/env node
import { createInterface } from "node:readline/promises";
import { stdin as input, stdout as output } from "node:process";
import { createDefaultHarness } from "./defaultHarness.js";
import { HttpModelClient } from "./model/HttpModelClient.js";
import { ScriptedModelClient } from "./model/ScriptedModelClient.js";

const endpoint = process.env.MODEL_ENDPOINT;
const modelName = process.env.MODEL_NAME ?? "qwen-local";

const model = endpoint
  ? new HttpModelClient({ endpoint, model: modelName, apiKey: process.env.MODEL_API_KEY })
  : new ScriptedModelClient([
    JSON.stringify({ type: "tool_call", tool: "search_notes", arguments: { query: "flight receipt", limit: 3 } }),
    JSON.stringify({ type: "final", message: "I found the flight receipt note with confirmation code ZX12Q." })
  ]);

const harness = createDefaultHarness(model, {
  confirm: async ({ tool, arguments: args, reason }) => {
    const rl = createInterface({ input, output });
    const answer = await rl.question(`${tool} requires confirmation (${reason}): ${JSON.stringify(args)}. Approve? [y/N] `);
    rl.close();
    return answer.trim().toLowerCase() === "y";
  }
});

const prompt = process.argv.slice(2).join(" ") || "Find my flight receipt";
const result = await harness.run(prompt);

console.log(result.final);
if (process.env.DEBUG_TRACE === "1") {
  console.log(JSON.stringify(result.trace, null, 2));
}
