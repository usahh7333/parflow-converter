# Contributing to ParFlow

Thanks for helping make local file conversion faster and more private.

## Before you start

- Keep core tools local and deterministic where possible.
- Do not add an AI service, API key, account, or network call to the core.
- If a tool needs the network, a system program, or an AI model, label it
  clearly and make a missing dependency fail with a useful error.
- Never commit `.env` files, credentials, private documents, or generated
  conversion outputs.

## Development

```bash
python -m pip install -r requirements.txt pytest
python -m pytest -q
python main.py demo
```

Add a focused test for every new tool or bug fix. For a new tool, also add it
to `core/registry.py`, wire it in `core/executor.py`, and document any
dependency that is not part of the default local core.
