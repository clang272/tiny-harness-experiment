export function createCalculatorTool() {
  return {
    name: "calculator",
    description: "Evaluate a simple arithmetic expression with numbers and operators.",
    sideEffect: false,
    schema: {
      description: "Simple arithmetic expression.",
      properties: {
        expression: { type: "string", required: true, description: "Expression such as 18% of 74.50 or (2 + 3) * 4." }
      }
    },
    validate(args) {
      const expression = normalizeExpression(String(args.expression).trim());
      if (!/^[0-9+\-*/().%\s]+$/.test(expression)) {
        throw new Error("Expression contains unsupported characters.");
      }
      return { expression };
    },
    execute(args) {
      const expression = String(args.expression);
      // The validator limits characters to arithmetic tokens before evaluation.
      const value = Function(`"use strict"; return (${expression});`)();
      if (typeof value !== "number" || !Number.isFinite(value)) {
        return { ok: false, error: "Expression did not produce a finite number." };
      }
      return { ok: true, result: { value } };
    }
  };
}

function normalizeExpression(expression) {
  return expression.replace(/(\d+(?:\.\d+)?)\s*%\s*of\s*(\d+(?:\.\d+)?)/gi, "($1 / 100) * $2");
}
