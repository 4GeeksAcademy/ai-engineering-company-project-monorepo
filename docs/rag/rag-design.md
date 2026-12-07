# HealthCore RAG Design

## Scope and safeguards

This knowledge base contains only the four synthetic HealthCore policy and procedure documents listed in the Milestone 7 briefing. It contains no patient records or patient-like examples. The intended users are patient coordinators; answers should be clear and empathetic, must not invent coverage, fees, or service commitments, and must tell coordinators to verify unlisted insurance with Billing. For unspecified countries, insurance answers should distinguish US from UK terms. Medicare and Medicaid patients must never be told they owe a no-show fee.

## Request and indexing flow

1. `setup()` reads all four files under `docs/company-knowledge-base/`, creates semantic chunks, embeds each chunk, and replaces the `healthcore_knowledge` Qdrant collection.
2. The collection stores the vector plus `company`, `source_document`, `section`, `language`, `chunk_index`, and `text` payload values.
3. `POST /knowledge/query` validates an authenticated coordinator's question and calls `query()`; it does not implement retrieval itself.
4. `query()` calls `retrieve()`, which embeds the question with the same embedding model, asks Qdrant for at most five nearest points, and filters scores below the minimum.
5. `generate_answer()` assembles the surviving text and source labels into a grounded prompt, calls the separate chat model, and returns the generated answer. An empty retrieval is still sent to generation with an explicit no-context message.
6. The API returns only `{ "answer": "..." }`; Qdrant payloads, point objects, and similarity scores are not exposed.

The backoffice's `/knowledge` page submits questions through the authenticated same-origin API proxy and renders loading, error, and answer states. It warns users not to enter patient-identifying details.

## Chunking and idempotence

The parser keeps Markdown titles and short section labels as metadata, treats each complete list item or paragraph as a chunk, and joins wrapped lines within an item. This fits these short policy files: insurance geography, eligibility conditions, fee exceptions, and procedure steps remain discrete and attributable instead of being cut at an arbitrary character limit. There is no overlap or text truncation. Current parsed counts are 8 insurance, 7 appointment-policy, 8 referral-process, and 9 new-patient-checklist chunks (32 total); each source is guarded to produce at least three.

For development, `setup()` uses a clear-and-reload strategy. It computes all vectors before deleting the existing collection, uses stable UUID5 point IDs derived from source and chunk index, then creates the cosine collection and upserts the full corpus. Re-running with unchanged documents is deterministic, but the collection is replaced rather than incrementally merged.

## Models, vectors, and threshold

The embedding and generation clients are separate OpenAI-compatible clients and use separate environment values:

- Embedding: `RAG_EMBEDDING_MODEL`, `RAG_EMBEDDING_API_KEY`, and optional `RAG_EMBEDDING_BASE_URL`.
- Generation: `RAG_GENERATION_MODEL`, `RAG_GENERATION_API_KEY`, and optional `RAG_GENERATION_BASE_URL`.
- Qdrant: `RAG_QDRANT_URL` (defaults to `http://localhost:6333`; Compose uses `http://qdrant:6333`).

Both model identifiers are configured separately in the ignored local API `.env`; their values and URLs are intentionally not copied into tracked documentation. The configured embedding model was exercised successfully to index the corpus. Qdrant stores 32 points with 1024-dimensional vectors and cosine distance. Text is UTF-8 Markdown; the current chunker collapses line breaks and trims whitespace before embedding, with no additional normalization.

`retrieve()` currently defaults to a minimum cosine score of `0.35` and returns fewer than `k` results when hits fall below it. Against the indexed collection, the eight-question evaluator measured Recall@3 of `75%` at that default. An explicit `min_score=0.30` experiment reached `87.5%`, because the unlisted-insurance policy passage scored `0.312`. However, `RAG_MIN_SCORE` is not currently read by `data/pipelines/rag.py`, so the threshold change is **not yet active in the standard pipeline or API**. The editor's Copilot exclusion blocked editing that module; this remains the main code completion item. The new-patient bring-list question retrieves relevant list items in its top three, although the current golden record only recognizes the valid-ID item, which ranked fourth; broaden that record's accepted evidence before treating the score as final.

## Local operation

1. Copy `services/api/.env.example` to `services/api/.env` and set the separate 4Geeks-provided model IDs, API keys, and base URLs. Do not commit the resulting `.env`.
2. Start the stack with `docker compose up --build api qdrant` (or run Qdrant separately and configure its URL); Compose also requires `SECRET_KEY` in the shell or root `.env`.
3. Index the source corpus with `uv run --project services/api python -c "from data.process.rag import setup; print(setup())"`.
4. Run unit tests with `uv run --project services/api python -m pytest tests/pipelines/test_rag.py services/api/tests/test_knowledge.py`.
5. Run Recall@3 with `uv run --project services/api python -m data.eval.evaluate_rag`.

The endpoint and UI are intended for internal coordinator use behind the existing authenticated backoffice. The dataset intentionally excludes patient data; do not extend it with patient examples or send PHI in query text.

## Verified live examples

- Question: “What should a new patient bring to their first appointment?” The model returned the ID document, insurance card when applicable, and medication list when relevant, cited `new-patient-checklist`, and noted the shorter consultation if the history form is incomplete.
- Question: “Do you accept an insurance plan not listed in the policy?” The model instructed coordinators to verify with Billing before confirming and cited `insurance-coverage`.

## Remaining completion gaps

- The standard `0.35` threshold produces `75%` Recall@3, below the required 80%. Although `0.30` was experimentally sufficient, the blocked pipeline module still hardcodes `0.35` and does not consume `RAG_MIN_SCORE`.
- The bring-list golden question should count any of its list entries as relevant evidence; the evaluation data file is editor-excluded, so this record could not be updated during this pass.
- The example environment file and data pipeline README are editor-excluded; the actual local API `.env` is configured, and the API README documents the variables.