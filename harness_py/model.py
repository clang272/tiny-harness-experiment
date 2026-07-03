from dataclasses import dataclass


@dataclass
class ChatMessage:
    role: str
    content: str


@dataclass
class GenerateResponse:
    text: str
    usage: dict | None = None


class ModelClient:
    def generate(self, messages: list[ChatMessage], max_tokens: int, temperature: float) -> GenerateResponse:
        raise NotImplementedError


class ScriptedModelClient(ModelClient):
    def __init__(self, responses: list[str]):
        self.responses = list(responses)
        self.requests: list[dict] = []

    def generate(self, messages: list[ChatMessage], max_tokens: int, temperature: float) -> GenerateResponse:
        self.requests.append({"messages": messages, "max_tokens": max_tokens, "temperature": temperature})
        if not self.responses:
            return GenerateResponse('{"type":"final","message":"No scripted response remains."}')
        return GenerateResponse(self.responses.pop(0))
