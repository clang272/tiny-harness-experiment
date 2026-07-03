# iOS Integration Plan

The iOS app should not let the local model access other apps directly. The model emits a JSON request, and the app decides whether an approved native tool can satisfy it.

## Runtime Adapter

Start with a `ModelClient` equivalent backed by one of:

- `llama.cpp` with Metal and a Qwen GGUF model
- MLX Swift, if the selected model format is supported
- Core ML, if a converted model is already available

Recommended first GGUF shape:

- Qwen 2B-class instruct model
- `Q4_K_M` or similar 4-bit quantization
- 2048 context while measuring memory
- temperature `0.0` to `0.2`

For development, the repository now has an OpenAI-compatible HTTP adapter in both the Node and Python harnesses. That lets you prototype against `llama.cpp` server first, then replace the adapter with an in-process iOS runtime later.

On the remote Linux host, use:

```bash
python3 scripts/setup_llama_cpp.py
python3 scripts/download_qwen_gguf.py
bash scripts/run_llama_server.sh
```

That path is a development stand-in for the eventual on-device iOS adapter. The iOS version should keep the same `ModelClient` boundary but call the local runtime directly instead of HTTP.

## Tool Surfaces

Start with app-owned tools:

- local notes
- imported files
- local retrieval index
- calculator
- current time

Then add permissioned Apple APIs:

- Reminders and Calendar through `EventKit`
- Contacts through `Contacts`
- Photos through `Photos`
- Location through `CoreLocation`

Cross-app data should be user-mediated:

- document picker
- share extension
- Shortcuts/App Intents
- clipboard, with explicit UX

## Confirmation Rules

Read-only tools may run automatically inside the app sandbox. Side-effect tools must show native confirmation before execution.

Examples:

- `search_notes`: auto-allow
- `get_note_detail`: auto-allow for app-owned notes
- `create_reminder`: confirm
- `send_message`: confirm every time, or leave out of the prototype
- `delete_*`: deny in the prototype

## Swift Interfaces

The core shape should mirror the prototype:

```swift
protocol ModelClient {
    func generate(messages: [ChatMessage], maxTokens: Int, temperature: Double) async throws -> String
}

protocol Tool {
    var name: String { get }
    var description: String { get }
    var sideEffect: Bool { get }

    func validate(arguments: [String: JSONValue]) throws -> [String: JSONValue]
    func execute(arguments: [String: JSONValue], context: HarnessContext) async throws -> ToolResult
}
```

The model never receives direct object handles or framework access. It receives compact JSON tool results only.
