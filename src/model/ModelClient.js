/**
 * @typedef {{ role: "system" | "user" | "assistant" | "tool", content: string }} ChatMessage
 * @typedef {{ messages: ChatMessage[], maxTokens: number, temperature: number }} GenerateRequest
 * @typedef {{ text: string, usage?: { inputTokens?: number, outputTokens?: number } }} GenerateResponse
 */

export class ModelClient {
  /** @param {GenerateRequest} _request @returns {Promise<GenerateResponse>} */
  async generate(_request) {
    throw new Error("ModelClient.generate must be implemented.");
  }
}
