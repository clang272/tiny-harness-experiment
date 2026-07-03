import { isPlainObject } from "./actionParser.js";

export class ValidationError extends Error {
  constructor(message, details = []) {
    super(message);
    this.name = "ValidationError";
    this.details = details;
  }
}

/**
 * @typedef {"string" | "number" | "boolean" | "object"} PrimitiveType
 * @typedef {{ type: PrimitiveType, required?: boolean, enum?: unknown[], description?: string }} FieldSchema
 * @typedef {{ description: string, properties: Record<string, FieldSchema> }} ToolSchema
 */

/**
 * @param {ToolSchema} schema
 * @param {Record<string, unknown>} args
 * @returns {Record<string, unknown>}
 */
export function validateArguments(schema, args) {
  const errors = [];
  const validated = {};

  for (const [name, field] of Object.entries(schema.properties)) {
    const value = args[name];

    if (value === undefined || value === null) {
      if (field.required) {
        errors.push(`${name} is required`);
      }
      continue;
    }

    if (!matchesType(value, field.type)) {
      errors.push(`${name} must be ${field.type}`);
      continue;
    }

    if (field.enum && !field.enum.includes(value)) {
      errors.push(`${name} must be one of ${field.enum.join(", ")}`);
      continue;
    }

    validated[name] = value;
  }

  for (const name of Object.keys(args)) {
    if (!schema.properties[name]) {
      errors.push(`${name} is not a supported argument`);
    }
  }

  if (errors.length > 0) {
    throw new ValidationError("Tool arguments failed validation.", errors);
  }

  return validated;
}

/**
 * @param {unknown} value
 * @param {PrimitiveType} type
 */
function matchesType(value, type) {
  if (type === "object") {
    return isPlainObject(value);
  }
  return typeof value === type;
}

/**
 * @param {import("./registry.js").Tool[]} tools
 */
export function renderToolInstructions(tools) {
  return tools.map((tool) => ({
    name: tool.name,
    description: tool.description,
    parameters: tool.schema.properties
  }));
}
