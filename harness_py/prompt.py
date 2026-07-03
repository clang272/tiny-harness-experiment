import json

from .registry import Tool


def build_system_prompt(tools: list[Tool]) -> str:
    tool_specs = [
        {
            "name": tool.name,
            "description": tool.description,
            "parameters": {
                name: {
                    "type": field.type,
                    "required": field.required,
                    "enum": field.enum,
                    "description": field.description,
                }
                for name, field in tool.schema.properties.items()
            },
        }
        for tool in tools
    ]
    return "\n".join(
        [
            "You are a local assistant running on a phone.",
            "You must respond with exactly one JSON object and no markdown.",
            'Answer directly with: {"type":"final","message":"..."}',
            'Call one tool with: {"type":"tool_call","tool":"tool_name","arguments":{}}',
            "Do not invent tools or tool results.",
            f"Available tools: {json.dumps(tool_specs, separators=(',', ':'))}",
        ]
    )


def build_repair_prompt(error_message: str, raw: str) -> str:
    return "\n".join(
        [
            "Your previous response was rejected by the harness.",
            f"Reason: {error_message}",
            "Return exactly one valid JSON object using the required schema.",
            f"Rejected response: {raw}",
        ]
    )
