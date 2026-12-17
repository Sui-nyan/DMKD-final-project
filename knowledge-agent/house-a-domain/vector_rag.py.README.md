# vector_rag demo (resume on another machine)

Flat-embedding comparison path for the KG chat demo. Same release filter,
no entity resolution: cosine top-k over baked chunks, then the existing
Gemini evidence selection. Request with `"engine": "vector"` on
`POST /api/rag/chat` (default is still `kg`).

## Files to bring
- vector_rag.py
- validate_vector_rag.py
- retrieval.py (shared `visible()` filter)
- app.py (`engine` route)
- vector-index.partial.json (baked progress; skip if you start fresh)

Also needed, gitignored:
- runtime/document-index.json (or rebuild: `python kg_store.py build && python retrieval.py build`)
- runtime/rdf-store + store-manifest.json for the release filter

## Continue the bake
Put keys in `.env.local` or `.env` (or environment):
`GEMINI_API_KEY=...` and optionally `GEMINI_API_KEY_2=...`.
Keys must have remaining quota; keys in the same Google project share the cap.

    python3 vector_rag.py build

Resumes from `vector-index.partial.json`, saves after each batch, rotates
keys on 429, honors `Retry-After`/`retryDelay`, caps waits at 60s.
A `retryDelay` around 60000s means the quota is exhausted — stop and use
another key/project instead of waiting.
When done it writes `vector-index.json` and removes the partial file.
Ship `vector-index.json` with the code (Docker `COPY . .` picks it up).

## Test and demo
    python3 validate_vector_rag.py

Start the KG service, then:

    curl -X POST http://127.0.0.1:8765/api/rag/chat \
      -H 'Content-Type: application/json' \
      -d '{"question":"這個櫃子的估價是多少？","houseId":"HOUSE-A","engine":"vector"}'

Drop `"engine"` for the KG answer. Response shows `retrievalMethod`
and `embeddingUsed`.
