# Roadmap: production-grade RAG over uploaded regulatory PDFs

Goal: a user uploads a PDF (regulations, guidance, policies) and, a few moments later, asks questions about it.
Answers cite the exact clause and page, or say clearly "not in the documents". The system copes with messy
real-world files (browser printouts, scans, several documents merged into one) and tells the user how well each
page could be read. Built step by step, with every decision written down and measured.

## Working rules

1. **Small steps.** Each step is one or a few small commits. Nothing gets committed in one big drop.
2. **Explainability.** Each step ends with:
   - a short **learning note** in `docs/notes/` that explains the concept in plain words
   - an **ADR** (decision record) in `docs/adr/` for any real choice: the options, what was chosen, and why
   - tests for the code added
   - a checklist of **"can I explain this?"** questions. A step is done only when the owner can answer them without notes.
3. **Measure before improving.** First build a plain end-to-end baseline, then build the evaluation, then add each
   "advanced" technique one at a time and record whether the numbers actually improved.
4. **Own the core pipeline.** No agent framework here. Small libraries (a parser, a client) are fine.
   Agent frameworks come in project 2.
5. **Licenses compatible with MIT.** This repo is MIT, so every dependency and model must be under a permissive
   license (MIT, BSD, Apache-2.0, ISC, PSF, PostgreSQL). No GPL/AGPL/LGPL, no source-available licenses
   (Elastic License, BSL, SSPL), no non-commercial model weights. The license is checked before a package is added,
   recorded in `docs/THIRD_PARTY_LICENSES.md`, and enforced in CI.

## Test documents

Users bring their own files, so the repo ships no built-in library ([ADR-002](adr/002-upload-first.md)).
Public CBUAE documents are the **test set** instead: we measure page checks, parsing, document detection and
answer quality against them.

`CBUAE Rulebook Risk.pdf` is exactly the kind of file a customer uploads: 4 documents merged into one PDF
(172 pages):

| PDF pages | Document | Issued |
|---|---|---|
| 1–58 | Credit Risk Management Regulation + Standards (C 3/2024) | effective 30/11/2024 |
| 59–84 | AML/CFT Guidance: Digital ID for CDD | 31 Oct 2022 |
| 85–130 | AML/CFT Guidance: Suspicious Transaction Reporting | 3 Aug 2022 |
| 131–172 | AML/CFT Guidance: CDD/KYC and Record-Keeping | Oct 2025 |

Known traps: on 30 of the 58 credit-risk pages the bold words (every defined term) were saved as drawn shapes,
not text ([ADR-001](adr/001-pdf-parser.md)); each document restarts its own page numbering; a
"CBUAE Classification: Public" header repeats on every page; tables with multi-line cells; tables of contents;
the PDF file has some internal damage.

`data/manifest.yaml` records the right answers for this file (where each document starts, its title and dates),
so it is the ground truth for document detection (1.4). Added later as more test documents: DFSA rulebook module
and FATF Recommendations (or Basel BCBS 239).

## Proposed stack (each choice gets an ADR when it is made)

Licenses below are as last known and must be re-checked against each project's current LICENSE file when the
package is added.

| Concern | Proposal | License | Alternatives to compare in the ADR |
|---|---|---|---|
| Language / tooling | Python 3.12, uv, ruff, pytest | Apache-2.0/MIT, MIT, MIT | poetry (MIT) |
| Parsing | **Docling** (chosen, ADR-001) + pdfplumber for the page check + RapidOCR on ONNX Runtime for OCR | MIT / MIT / Apache-2.0, MIT | pypdf (BSD-3), Unstructured (Apache-2.0) |
| Data models | Pydantic | MIT | — |
| Vector DB | Qdrant in Docker + qdrant-client | Apache-2.0 | pgvector (PostgreSQL license) |
| Embeddings | BGE-M3 running locally (dense + sparse from one model) | MIT | hosted APIs (paid, terms of service instead of a license) |
| Reranker | bge-reranker-v2-m3 cross-encoder | Apache-2.0 | Cohere Rerank (paid API) |
| Near-dup detection | datasketch (MinHash) | MIT | — |
| LLM | Claude Opus 5.5 (`claude-opus-5-5`) via the `anthropic` SDK | SDK: MIT; model: API terms | a cheaper model for query rewriting / judging, only if evals show quality holds |
| API | FastAPI | MIT | — |
| Background jobs | decided in a Phase 7 ADR | — | FastAPI BackgroundTasks, arq (MIT), RQ (BSD) |
| Auth | an API key per user first | — | OAuth / OIDC later |
| Evaluation | own retrieval metrics + Ragas | Apache-2.0 | DeepEval (Apache-2.0) |
| Observability | OpenTelemetry + Langfuse (self-hosted core) | Apache-2.0 / MIT (core only, not its `ee` folders) | — |
| Demo UI | Streamlit | Apache-2.0 | Gradio (Apache-2.0) |
| License check | pip-licenses in CI | MIT | liccheck |

**Ruled out on license:** PyMuPDF (AGPL-3.0 or paid commercial), Arize Phoenix (Elastic License 2.0),
any model whose weights are non-commercial (e.g. CC-BY-NC).

**Test documents** are not code dependencies, but they have terms too: CBUAE, DFSA and FATF publish them
publicly. Keep the PDFs out of git, and store only the source URL and a download script.

## Phases

### Phase 0: Foundation
- 0.1 Project skeleton: `pyproject.toml`, `src/` layout, ruff, pytest, `.env.example`, Makefile
- 0.2 `docker-compose.yml` with Qdrant
- 0.2b License policy: `docs/THIRD_PARTY_LICENSES.md` + a pip-licenses check that fails on GPL/AGPL/LGPL/source-available
- 0.3 Test-document manifest: split the merged PDF into its 4 source documents, with `data/manifest.yaml` (title,
  issuer, issue date, PDF page range, source URL). The raw PDFs stay out of git.
- 0.4 Parser spike: run pdfplumber, Docling and pypdf on the hard pages (definitions on pp. 2–3, a table, a TOC page) and write ADR-001
- 0.5 Upload-first design: ADR-002 (users upload files; a page check before parsing; two-pass ingestion;
  documents kept separate per user)

*Can I explain:* why `src/` layout? why keep raw data out of git? why did the chosen parser win? why is an AGPL
dependency a problem in an MIT repo? why build for uploads instead of a fixed library, and what do the CBUAE files
become?

### Phase 1: Ingestion pipeline (a library and a CLI first; the API wraps it in Phase 7)
- 1.1 Intake: sha256 of the file, duplicate check (per user), "is this really a PDF?", size and page limits,
  password-protected files rejected with a clear message. An upload record: upload_id, owner_id, status
- 1.2 Page check: label every page *good text*, *drawn as shapes*, *scanned*, *broken text* or *empty*, from cheap
  pdfplumber signals (character count, fonts, letter-sized curves, image coverage). Tested on CBUAE pages whose
  answer we know
- 1.3 Parse by page type: Docling for every page; targeted OCR for the drawn-as-shapes regions; full-page OCR for
  scanned or broken pages, marked low confidence. Every page keeps its quality label
- 1.4 Document detection: find the separate documents inside one upload (page numbering that restarts, title
  pages). It must find the manifest's 4 starts (pages 1, 59, 85, 131). The user confirms or corrects it in the UI (10.2)
- 1.5 Cleaning: drop repeated headers/footers and TOC pages, fix hyphenation, keep the document's own page label
- 1.6 Structure: rebuild the document → article/section → clause tree (e.g. `3.16`, `3.16(c)`)
- 1.7 Metadata schema (Pydantic): owner_id, upload_id, doc_id, title, issuer, doc_type, issue/effective date,
  version, clause_id, section path, page label, PDF page, page quality, which pass produced the chunk
- 1.8 Glossary extraction: the defined terms table (term → definition → clause)
- 1.9 Ingestion report, printed by `rag ingest file.pdf`: pages, documents found, pages read partly or fully by
  OCR, unreadable pages, and a tip when the file looks like a printout or a scan

*Can I explain:* why check each page before parsing? why not trust an OCR'd page as much as a text page? how do
we know document detection works? why does structure matter more than character counts for legal text? what
breaks if page labels are wrong?

### Phase 2: Chunking
- 2.1 Clause-level child chunks + parent sections (parent-child retrieval)
- 2.2 Contextual prefix on every chunk ("CBUAE Credit Risk Regulation > Art. 3 > 3.16 Provisioning…")
- 2.3 Deduplication: exact (content hash) and near-duplicate (MinHash). Ingesting the same file again replaces
  its chunks and never duplicates them
- 2.4 Chunk statistics report (size distribution, orphan chunks)

*Can I explain:* chunk size trade-offs; why search small chunks but give the model the larger parent; how dedup works.

### Phase 3: Baseline end-to-end (deliberately simple)
- 3.1 Embed + index into Qdrant (dense only) with payload indexes on `owner_id` and `doc_id`. Every search is
  filtered by owner from day one
- 3.2 Plain top-k retrieval
- 3.3 Generation with Claude: grounded prompt, answers must cite clause + page
- 3.4 CLI: `rag ask "..."`

*Can I explain:* what an embedding is; cosine similarity; what the prompt tells the model and why.

### Phase 4: Evaluation (before any optimisation)
- 4.1 Golden set on the test documents: ~60 questions with the expected clause(s). Mix: single-fact, definition,
  cross-document, multi-hop, numeric/threshold, questions whose answer sits on an OCR'd page or in a defined term,
  and **unanswerable** questions (multi-turn cases are added in 7.4)
- 4.2 Retrieval metrics: recall@k, MRR, hit rate
- 4.3 Answer metrics: faithfulness, answer relevance, citation correctness, correct refusals
- 4.4 Baseline scorecard committed to `eval/results/`, and the eval run in CI on every PR

*Can I explain:* why measure retrieval and generation separately? how is an LLM judge checked against human labels?

### Phase 5: Retrieval improvements (one at a time, each measured against the baseline)
- 5.1 Hybrid search: dense + sparse/BM25 with reciprocal rank fusion
- 5.2 Cross-encoder reranking
- 5.3 Parent expansion + contextual chunks
- 5.4 Glossary injection: add definitions for defined terms found in the question or the retrieved chunks
- 5.5 Metadata filtering and routing (which document? prefer the newer guidance)
- 5.6 Query rewriting and sub-question decomposition for multi-hop questions

*Can I explain:* why keyword search still matters (clause numbers, acronyms); what RRF does; bi-encoder vs cross-encoder.

### Phase 6: Answer quality and safety
- 6.1 "Not in the documents": retrieval score threshold + model instruction + eval cases
- 6.2 Citation verification: check that every cited claim really appears in the cited chunk
- 6.3 Uploaded documents are untrusted: prompt-injection guardrails (instructions hidden in a PDF, e.g. white or
  tiny text); input/output validation
- 6.4 Answer format: short answer, supporting clauses, confidence
- 6.5 Low-confidence pages: when an answer cites a page read by OCR, say so and point to the original page

### Phase 7: Serving
- 7.1 FastAPI: `POST /documents` (upload, returns a job id), `GET /documents/{id}` (status + ingestion report),
  `DELETE /documents/{id}`, `/ask` (streaming), `/health`
- 7.2 Caching: prompt caching for the system prompt; a result cache for repeated questions
- 7.3 Background ingestion worker: a separate process/container that holds Docling and the OCR models, so the API
  image stays small and fast. The job queue is chosen in an ADR. Parsing runs with time and memory limits
- 7.4 Conversation memory, so follow-up questions work ("what about Islamic banks?" after a question on provisioning):
  - session store keyed by `session_id` (in memory first, then Redis or SQLite)
  - turn each follow-up into a standalone question using the chat history *before* retrieval, so search never
    sees "it" or "that rule"
  - keep the last N turns verbatim and summarise older ones, so the prompt stays small
  - remember which documents and clauses earlier answers cited, and filter or boost them on follow-ups
  - multi-turn cases in the golden set (follow-up, topic switch, a follow-up whose answer is not in the documents)
- 7.5 Two-pass ingestion: a fast pass (pypdf text + keyword search, ready in seconds) so the user can ask right
  away; then a full pass (Docling + OCR) replaces the chunks page by page. The status shows progress, and answers
  say when they come from the fast pass
- 7.6 Users and privacy:
  - an API key per user first
  - `owner_id` on every chunk, and a search function that cannot run without an owner
  - a CI test that user B never retrieves user A's chunks
  - deleting a document removes the file, its chunks and its cache entries; a retention period for uploads
  - an audit log of uploads, questions and deletions

*Can I explain:* why does parsing run in a separate worker? what does the user get during the fast pass, and what
changes after the full pass? how do we guarantee one user never sees another user's chunks? why is duplicate
detection per user and not global? why rewrite the follow-up before retrieval instead of just sending the whole
chat? where memory lives and when it is cleared? how memory can make answers wrong (a stale topic carried into a
new question)?

### Phase 8: Observability and feedback
- 8.1 Tracing for every request: retrieval, rerank, generation steps; for uploads, every ingestion step
- 8.2 Latency (p50/p95), tokens, cost per question; ingestion time per page, share of pages needing OCR, time from
  upload to first answer
- 8.3 Thumbs up/down feedback stored and fed into the golden set

### Phase 9: Multiple documents and versions
- 9.1 Add the DFSA module + FATF Recommendations as more test documents, through the same pipeline
- 9.2 Versions / effective dates: when a user uploads a newer version of a document they already have (same title,
  different checksum), mark the old one superseded; answer "as of" a date
- 9.3 Cross-document comparison questions in the eval set

### Phase 10: Showcase
- 10.1 README: problem, architecture diagram, design decisions, eval results table (baseline → final)
- 10.2 Small demo UI (Streamlit): upload, progress and ingestion report, confirm the detected documents, chat with
  citations. Plus a short demo video/GIF
- 10.3 Write-up: "What actually moved the metrics" (blog post / LinkedIn)

## Today (session 1)

| # | Step | Commit | Status |
|---|---|---|---|
| 1 | Project skeleton (0.1) + Qdrant compose file (0.2) + license policy (0.2b) | `chore: project skeleton` | committed |
| 2 | Data manifest + script that splits the merged PDF (0.3) | `feat(data): source manifest and splitter` | committed |
| 3 | Parser spike on the hard pages + ADR-001 (0.4) | `docs(adr): choose PDF parser` | ready for review |
| 4 | Upload-first design: ADR-002 + this roadmap update (0.5) | `docs(adr): upload-first architecture` | ready for review |

Each step: write the code → walk through it together → owner can answer the "can I explain" questions → owner commits.
