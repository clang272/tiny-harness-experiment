# Contributing

This is an early research prototype. Contributions should keep the harness small, inspectable, and easy to evaluate.

## Principles

- Treat the model as untrusted.
- Keep tool schemas short and explicit.
- Prefer deterministic validation over prompt-only safety.
- Add eval cases for behavior changes.
- Keep generated models, traces, and runtime binaries out of git.

## Checks

Run these before opening a PR:

```bash
python3 -m unittest discover -s python_tests
python3 -m harness_py.eval
npm test
npm run lint
```

## Good First Areas

- More eval cases for malformed JSON and policy edge cases
- Better iOS adapter notes
- Additional app-local tools with narrow schemas
- Trace summarization for real-model evals
