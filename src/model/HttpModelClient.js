import { ModelClient } from "./ModelClient.js";

export class HttpModelClient extends ModelClient {
  /**
   * OpenAI-compatible adapter for a local model server, e.g. llama.cpp server
   * running a Qwen GGUF model on-device or on a development machine.
   *
   * @param {{ endpoint: string, model: string, apiKey?: string, jsonMode?: boolean }} config
   */
  constructor(config) {
    super();
    this.endpoint = config.endpoint.replace(/\/$/, "");
    this.model = config.model;
    this.apiKey = config.apiKey ?? "local";
    this.jsonMode = config.jsonMode ?? true;
  }

  async generate(request) {
    const body = {
      model: this.model,
      messages: request.messages,
      temperature: request.temperature,
      max_tokens: request.maxTokens,
      stream: false
    };
    if (this.jsonMode) {
      body.response_format = { type: "json_object" };
    }

    const response = await fetch(`${this.endpoint}/chat/completions`, {
      method: "POST",
      headers: {
        "content-type": "application/json",
        authorization: `Bearer ${this.apiKey}`
      },
      body: JSON.stringify(body)
    });

    if (!response.ok) {
      throw new Error(`Model server returned ${response.status}: ${await response.text()}`);
    }

    const body = await response.json();
    return {
      text: body.choices?.[0]?.message?.content ?? "",
      usage: {
        inputTokens: body.usage?.prompt_tokens,
        outputTokens: body.usage?.completion_tokens
      }
    };
  }
}
