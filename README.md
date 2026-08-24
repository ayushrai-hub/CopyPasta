# Authorship Engine

Local-first writing transformation: paste a draft, get natural prose in your
chosen register while meaning, facts, citations, numbers, URLs, quotes and
code survive verbatim. Everything runs on your machine. No paid APIs, no
telemetry, no cloud.

> This is a writing-quality tool. It does not claim to make text
> "undetectable", does not score "percent human", and never optimizes against
> AI detectors.

## How it works

1. Deterministic analyzer profiles the document.
2. Protected spans (citations `[12]`, `(Smith, 2024)`, DOIs, URLs, emails,
   numbers, dates, code blocks, quoted text) are masked behind stable
   placeholders.
3. A local model (Ollama) rewrites the masked text under a style config.
4. Placeholders are restored; any loss fails the run.
5. Quality gate checks number/citation/URL multisets, structure, optional
   embedding similarity — the LLM can never override these.
6. One bounded repair pass if validation fails.

See `ARCHITECTURE.md`.

## Requirements

- macOS (Apple Silicon tested) or any machine with Ollama
- Python 3.12+, Node 20+
- [Ollama](https://ollama.com)

## Quick start

```bash
./scripts/bootstrap-macos.sh   # one-time setup helper
make dev                       # API on :8000, web on :3000
```

Manual:

```bash
ollama serve &
ollama pull llama3.2:3b        # fast default; qwen3:4b also works but thinks slowly on 8GB Macs

python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
(cd web && npm install)

.venv/bin/python -m uvicorn app.main:app --app-dir apps/api --port 8000 &
cd web && npm run dev
```

Open http://localhost:3000.

## Commands (`Makefile`)

| Command | What it does |
| --- | --- |
| `make setup` | create venv, install Python + web deps |
| `make dev` | run API + web locally |
| `make test` | backend pytest suite |
| `make lint` | ruff over `apps/api` |
| `make typecheck` | mypy (API) and tsc (web) |
| `make benchmark` | latency smoke against live Ollama |
| `make clean` | remove caches/build output |

## Privacy

Processing is local end-to-end. Documents are stored only in `data/app.db`
when history is enabled (toggle via `POST /api/v1/settings/history`). Style
samples never leave the machine and are deletable from the UI. Nothing is
logged except request metadata.

## Limitations

- English-first; metrics other languages untested.
- Semantic similarity requires `ollama pull nomic-embed-text`, else `null`.
- Very long documents are chunked by paragraph (~5500 chars), not semantic sections.
- Small local models sometimes produce awkward phrasing; QC catches factual/
  structural damage but not style imperfection.
- qwen3-family models run with thinking mode disabled for speed; on 8GB
  machines they are 10–30x slower than llama3.2:3b.

## License

MIT
