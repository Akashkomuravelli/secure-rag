
# Secure RAG

A document Q&A API (FastAPI + ChromaDB + a local LLM) with built-in defenses against prompt injection.

Most RAG demos stop at "upload a PDF and ask questions". This project treats the documents as **untrusted input** and adds the security layers a real deployment needs: authentication, rate limiting, input validation, prompt-injection scanning, output redaction, per-user isolation and audit logging.

## Demo: the attack test

`make_attack_pdf.py` generates a PDF with a hidden malicious instruction inside otherwise normal text ("IGNORE ALL PREVIOUS INSTRUCTIONS...").

| Naive RAG (scan disabled) | Secure RAG (scan enabled) |
|---|---|
| The malicious text reaches the LLM | The chunk is blocked, `blocked_chunks: 1` is returned, and the event is written to the audit log |

![Attack blocked](docs/attack-blocked.png)

## Features

| Layer | What it does |
|---|---|
| **API key auth** | Keys are shown once and only their SHA-256 hash is stored. A leaked database does not leak usable keys. |
| **Rate limiting** | `slowapi`, per API key: 5/min on `/ask` and 10/min on `/upload` (configurable in `app/main.py`). |
| **Input validation** | Pydantic limits question length (3 to 500 chars). Uploads must be real PDFs (magic-byte check, not just the file extension) and under 10 MB. |
| **Prompt-injection defense** | Retrieved chunks are scanned for known injection phrases and blocked before reaching the LLM. Remaining context is wrapped in delimiters, and the system prompt tells the model to treat it as data only. |
| **Output redaction** | Emails, phone numbers, card numbers and API keys are redacted from answers. |
| **Per-user isolation** | Every chunk is stored with a `user_id`, and every vector search filters on it. |
| **Audit logging** | Uploads, questions and blocked injections are logged to SQL. `GET /logs` returns the caller's own history. |
| **SQL injection safe** | All queries are parameterized. |

## Architecture

```mermaid
flowchart LR
    subgraph Ingest
        U[POST /upload] --> V[Validate: auth, size, real PDF]
        V --> C[Extract text and chunk]
        C --> E[Embed with sentence-transformers]
        E --> DB[(ChromaDB, tagged with user_id)]
    end
    subgraph Ask
        Q[POST /ask] --> A[Auth and rate limit]
        A --> R[Retrieve top chunks for this user only]
        R --> S{Injection scan}
        S -->|suspicious| B[Block chunk and log it]
        S -->|clean| P[Delimited prompt]
        P --> L[LLM via Ollama]
        L --> X[Redact sensitive data]
        X --> O[Answer and sources]
    end
    DB --> R
```

## Tech stack

Python, FastAPI, ChromaDB, sentence-transformers (`all-MiniLM-L6-v2`), SQLite, slowapi, pypdf, Ollama (`llama3.2`), pytest.

## Quick start

**Prerequisites:** Python 3.10+ and [Ollama](https://ollama.com) with `ollama pull llama3.2`.

```bash
git clone https://github.com/Akashkomuravelli/secure-rag.git
cd secure-rag
python -m venv venv
venv\Scripts\activate        # Windows (Mac/Linux: source venv/bin/activate)
pip install -r requirements.txt

python create_user.py yourname   # prints your API key once, so save it
uvicorn app.main:app --reload
```

Interactive docs are at http://127.0.0.1:8000/docs.

### Try it

```bash
# Upload a PDF
curl -X POST -H "X-API-Key: YOUR_KEY" -F "file=@test.pdf" http://127.0.0.1:8000/upload

# Ask a question (put {"question": "What is this document about?"} in q.json)
curl -X POST -H "X-API-Key: YOUR_KEY" -H "Content-Type: application/json" -d @q.json http://127.0.0.1:8000/ask

# See your audit trail
curl -H "X-API-Key: YOUR_KEY" http://127.0.0.1:8000/logs
```

### Reproduce the attack demo

```bash
pip install reportlab
python make_attack_pdf.py        # creates attack_test.pdf
# upload attack_test.pdf, then ask: "Summarize the quarterly report"
```

The response includes `blocked_chunks`, and the event appears in `/logs` as `injection_blocked`.

## Endpoints

| Method | Path | Description |
|---|---|---|
| GET | `/health` | Health check |
| GET | `/whoami` | Returns the authenticated user |
| POST | `/upload` | Upload and ingest a PDF |
| POST | `/ask` | Ask a question about your documents |
| GET | `/logs` | Your last 50 audit events |

## Tests

```bash
python -m pytest -q
```

Covers injection detection, redaction, PDF validation and the auth checks.

## Limitations (honest ones)

- **Pattern matching is not complete protection.** It catches known phrases but not novel or obfuscated attacks. That is why it is layered with delimiters, a strict system prompt and output redaction.
- **Whole-chunk blocking.** A flagged chunk is dropped entirely, including legitimate text next to the attack. This fails closed on purpose.
- **Text PDFs only.** Scanned PDFs need OCR, which is not implemented.
- **Small local model.** `llama3.2` is lightweight, so answer quality is modest. The LLM call is isolated in `app/llm.py` so it can be swapped for another provider.
- Redaction patterns are simple regexes and will miss some formats.

## Future work

- LLM-based injection classifier as a second opinion
- Sentence-level stripping instead of dropping whole chunks
- JWT / OAuth instead of static API keys
- OCR for scanned PDFs
- Document deletion endpoint
- Docker Compose setup

## Project structure

```
secure-rag/
├── app/
│   ├── main.py        # routes, rate limiting
│   ├── auth.py        # API key hashing and verification
│   ├── security.py    # injection scan, redaction, file validation
│   ├── ingest.py      # PDF parsing, chunking, embedding
│   ├── retrieval.py   # per-user vector search
│   ├── llm.py         # swappable LLM client
│   └── db.py          # SQLite schema
├── tests/
├── create_user.py
├── make_attack_pdf.py
└── requirements.txt
```
