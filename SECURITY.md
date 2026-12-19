# Security

ParFlow's core processes files locally and does not require an API key.
Optional network tools send only the input the user explicitly chooses for
that tool; they are labelled in `python main.py list-tools`.

Never commit `.env` files, credentials, private documents, or conversion
outputs. If you find a security issue, please report it privately to the
repository owner instead of opening a public issue with sensitive details.
