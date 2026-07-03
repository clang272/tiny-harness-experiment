from dataclasses import dataclass, field
from typing import Any, Literal

PrimitiveType = Literal["string", "number", "boolean", "object"]


class ValidationError(ValueError):
    def __init__(self, message: str, details: list[str] | None = None):
        super().__init__(message)
        self.details = details or []


@dataclass(frozen=True)
class FieldSchema:
    type: PrimitiveType
    required: bool = False
    enum: list[Any] | None = None
    description: str = ""


@dataclass(frozen=True)
class ToolSchema:
    description: str
    properties: dict[str, FieldSchema] = field(default_factory=dict)


def validate_arguments(schema: ToolSchema, args: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    validated: dict[str, Any] = {}

    for name, spec in schema.properties.items():
        value = args.get(name)
        if value is None:
            if spec.required:
                errors.append(f"{name} is required")
            continue
        if not _matches_type(value, spec.type):
            errors.append(f"{name} must be {spec.type}")
            continue
        if spec.enum is not None and value not in spec.enum:
            errors.append(f"{name} must be one of {', '.join(map(str, spec.enum))}")
            continue
        validated[name] = value

    for name in args:
        if name not in schema.properties:
            errors.append(f"{name} is not a supported argument")

    if errors:
        raise ValidationError("Tool arguments failed validation.", errors)

    return validated


def _matches_type(value: Any, expected: PrimitiveType) -> bool:
    if expected == "string":
        return isinstance(value, str)
    if expected == "number":
        return isinstance(value, int | float) and not isinstance(value, bool)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "object":
        return isinstance(value, dict)
    return False
