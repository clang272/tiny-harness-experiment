export class PolicyDecision {
  /**
   * @param {"allow" | "confirm" | "deny"} type
   * @param {string} reason
   */
  constructor(type, reason) {
    this.type = type;
    this.reason = reason;
  }
}

export class PolicyEngine {
  /**
   * @param {{ autoAllow?: string[], requireConfirmation?: string[], deny?: string[] }} rules
   */
  constructor(rules = {}) {
    this.autoAllow = new Set(rules.autoAllow ?? []);
    this.requireConfirmation = new Set(rules.requireConfirmation ?? []);
    this.deny = new Set(rules.deny ?? []);
  }

  /**
   * @param {import("./registry.js").Tool} tool
   * @param {Record<string, unknown>} _args
   */
  decide(tool, _args) {
    if (this.deny.has(tool.name)) {
      return new PolicyDecision("deny", `${tool.name} is disabled by policy.`);
    }
    if (this.requireConfirmation.has(tool.name) || tool.sideEffect) {
      return new PolicyDecision("confirm", `${tool.name} requires user confirmation.`);
    }
    if (this.autoAllow.has(tool.name) || !tool.sideEffect) {
      return new PolicyDecision("allow", `${tool.name} is read-only or explicitly allowed.`);
    }
    return new PolicyDecision("confirm", `${tool.name} is not explicitly allowed.`);
  }
}
