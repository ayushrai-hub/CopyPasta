# Architecture

```
                 ┌──────────────────┐
                 │  Next.js 16 UI   │  /  /history  /styles
                 └────────┬─────────┘
                          │ fetch JSON
                          ▼
                 ┌──────────────────┐
                 │  FastAPI :8000   │  app/main.py
                 └────────┬─────────┘
        ┌─────────────┬───┴────────┬──────────────┐
        ▼             ▼            ▼              ▼
   analyzer.py   pipeline.py   styles.py       db.py (sqlite3)
   (stats only)      │      (features+summary) data/app.db
                     ▼
              spans.py  ── mask citations/numbers/URLs/code/quotes
                     ▼
        InferenceProvider (Protocol)
          ├── OllamaProvider  → POST /api/generate (think off for qwen3)
          └── MockProvider    → tests only
                     ▼
              restore spans (fail-closed: lost span ⇒ FAILED)
                     ▼
              quality.py (deterministic; LLM cannot override)
                     ├── pass ──► result + history row
                     └── fail ──► ONE repair pass ──► re-check ──► best effort
```

## Pipeline stages (pipeline.py)

1. **analyze** – sentence/word counts, readability, markdown flags. Deterministic.
2. **protect** – regex span masking into stable `{{KIND_N}}` placeholders.
3. **transform** – chunked (~5500 chars) rewrite via provider with mode config +
   optional style-profile block. Placeholders enumerated explicitly in prompt.
4. **restore** – placeholders replaced by originals; any loss recorded.
5. **validate** – quality.check(): multiset equality of numbers, citation set
   equality, URL equality, leftover-placeholder scan, heading/paragraph
   structure, optional embedding cosine vs original.
6. **repair** – max one extra pass listing concrete failures; kept only if it
   improves or passes.
7. **report** – stages list surfaces real state incl. `failed`.

## Data model (SQLite, stdlib)

- `transformations(id, created_at, original, transformed, mode, model,
  word_count, quality_json, pipeline_version, prompt_version)`
- `style_profiles` + `style_samples` (cascade delete)
- `settings(key,value)` — history toggle

No migration framework: schema is `CREATE TABLE IF NOT EXISTS` (single-user
local DB). If columns ever change, ship a numbered SQL script in `scripts/`.

## Failure handling

| Condition | Behavior |
| --- | --- |
| Ollama down | 503 with exact fix instructions |
| Model output empty/garbage | QC fails → repair → possibly FAILED label |
| Lost protected span | `protected_span_integrity=false`, warning lists losses |
| Embedding model missing | `semantic_similarity: null` (never fabricated) |

## Security boundaries

- Request body size cap (`MAX_INPUT_CHARS`)
- User text escaped for `</DOCUMENT_CONTENT>` breakout before prompting
- CORS limited to localhost:3000
- Unhandled errors return opaque message + request id; details only in local logs
- No shell exec, no path parameters, no secrets in repo (`.env.example` only)
