import { ModelClient } from "./ModelClient.js";

export class ScriptedModelClient extends ModelClient {
  /** @param {string[]} responses */
  constructor(responses) {
    super();
    this.responses = [...responses];
    this.requests = [];
  }

  async generate(request) {
    this.requests.push(request);
    if (this.responses.length === 0) {
      return { text: JSON.stringify({ type: "final", message: "No scripted response remains." }) };
    }
    return { text: this.responses.shift() };
  }
}
