from dataclasses import dataclass
import json
from urllib.error import HTTPError
from urllib.request import Request, urlopen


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


class HttpModelClient(ModelClient):
    """Dependency-free OpenAI-compatible chat completions adapter."""

    def __init__(
        self,
        endpoint: str,
        model: str,
        api_key: str = "local",
        timeout_seconds: float = 120.0,
        json_mode: bool = True,
    ):
        self.endpoint = endpoint.rstrip("/")
        self.model = model
        self.api_key = api_key
        self.timeout_seconds = timeout_seconds
        self.json_mode = json_mode

    def generate(self, messages: list[ChatMessage], max_tokens: int, temperature: float) -> GenerateResponse:
        payload = {
            "model": self.model,
            "messages": [{"role": message.role, "content": message.content} for message in messages],
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False,
        }
        if self.json_mode:
            payload["response_format"] = {"type": "json_object"}
        request = Request(
            f"{self.endpoint}/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "content-type": "application/json",
                "authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )
        try:
            with urlopen(request, timeout=self.timeout_seconds) as response:
                body = json.loads(response.read().decode("utf-8"))
        except HTTPError as error:
            detail = error.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"Model server returned {error.code}: {detail}") from error

        text = body.get("choices", [{}])[0].get("message", {}).get("content", "")
        usage = body.get("usage")
        return GenerateResponse(text=text, usage=usage)
