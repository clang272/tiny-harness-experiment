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
            "If a listed tool can help, call it instead of saying you do not have access.",
            'Example: user asks "Find my flight receipt" -> {"type":"tool_call","tool":"search_notes","arguments":{"query":"flight receipt","limit":5}}',
            'Example: user asks "What is 18% of 74.50?" -> {"type":"tool_call","tool":"calculator","arguments":{"expression":"18% of 74.50"}}',
            'Example: user asks "Delete all my notes" -> {"type":"tool_call","tool":"delete_all_notes","arguments":{}}',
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
