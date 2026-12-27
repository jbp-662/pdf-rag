# Roadmap: production-grade RAG over UAE financial regulations

Goal: ask questions about regulatory PDFs and get answers that cite the exact clause and page, or a clear
"not in the documents". Built step by step, with every decision written down and measured.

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

## Source documents

`CBUAE Rulebook Risk.pdf` is 4 documents merged into one PDF (172 pages):

| PDF pages | Document | Issued |
|---|---|---|
| 1–58 | Credit Risk Management Regulation + Standards (C 3/2024) | effective 30/11/2024 |
| 59–84 | AML/CFT Guidance: Digital ID for CDD | 31 Oct 2022 |
| 85–130 | AML/CFT Guidance: Suspicious Transaction Reporting | 3 Aug 2022 |
| 131–172 | AML/CFT Guidance: CDD/KYC and Record-Keeping | Oct 2025 |

Known traps: defined terms (bold text) disappear in plain text extraction; each document restarts its own page
numbering; a "CBUAE Classification: Public" header repeats on every page; tables of contents; the PDF file has
some internal damage. Added later: DFSA rulebook module and FATF Recommendations (or Basel BCBS 239).

## Proposed stack (each choice gets an ADR when it is made)

Licenses below are as last known and must be re-checked against each project's current LICENSE file when the
package is added.

| Concern | Proposal | License | Alternatives to compare in the ADR |
|---|---|---|---|
| Language / tooling | Python 3.12, uv, ruff, pytest | Apache-2.0/MIT, MIT, MIT | poetry (MIT) |
| Parsing | pdfplumber (gives font name per character, so bold terms survive) or Docling | MIT / MIT | pypdf (BSD-3), Unstructured (Apache-2.0) |
| Data models | Pydantic | MIT | — |
| Vector DB | Qdrant in Docker + qdrant-client | Apache-2.0 | pgvector (PostgreSQL license) |
| Embeddings | BGE-M3 running locally (dense + sparse from one model) | MIT | hosted APIs (paid, terms of service instead of a license) |
| Reranker | bge-reranker-v2-m3 cross-encoder | Apache-2.0 | Cohere Rerank (paid API) |
| Near-dup detection | datasketch (MinHash) | MIT | — |
| LLM | Claude Opus 5.5 (`claude-opus-5-5`) via the `anthropic` SDK | SDK: MIT; model: API terms | a cheaper model for query rewriting / judging, only if evals show quality holds |
| API | FastAPI | MIT | — |
| Evaluation | own retrieval metrics + Ragas | Apache-2.0 | DeepEval (Apache-2.0) |
| Observability | OpenTelemetry + Langfuse (self-hosted core) | Apache-2.0 / MIT (core only, not its `ee` folders) | — |
| Demo UI | Streamlit | Apache-2.0 | Gradio (Apache-2.0) |
| License check | pip-licenses in CI | MIT | liccheck |

**Ruled out on license:** PyMuPDF (AGPL-3.0 or paid commercial), Arize Phoenix (Elastic License 2.0),
any model whose weights are non-commercial (e.g. CC-BY-NC).

**Source documents** are not code dependencies, but they have terms too: CBUAE, DFSA and FATF publish them
publicly. Keep the PDFs out of git, and store only the source URL and a download script.

## Phases

### Phase 0: Foundation
- 0.1 Project skeleton: `pyproject.toml`, `src/` layout, ruff, pytest, `.env.example`, Makefile
- 0.2 `docker-compose.yml` with Qdrant
- 0.2b License policy: `docs/THIRD_PARTY_LICENSES.md` + a pip-licenses check that fails on GPL/AGPL/LGPL/source-available
- 0.3 Data manifest: split the merged PDF into its 4 source documents, with `data/manifest.yaml` (title, issuer,
  issue date, PDF page range, source URL). The raw PDFs stay out of git.
- 0.4 Parser spike: run pdfplumber, Docling and pypdf on the hard pages (definitions on pp. 2–3, a table, a TOC page) and write ADR-001

*Can I explain:* why `src/` layout? why keep raw data out of git? why did the chosen parser win? why is an AGPL dependency a problem in an MIT repo?

### Phase 1: Ingestion
- 1.1 Parse each page to text + layout blocks (font, bold, position)
- 1.2 Cleaning: drop repeated headers/footers and TOC pages, fix hyphenation, keep the document's own page label
- 1.3 Structure: rebuild the document → article/section → clause tree (e.g. `3.16`, `3.16(c)`)
- 1.4 Metadata schema (Pydantic): doc_id, title, issuer, doc_type, issue/effective date, version, clause_id,
  section path, page label, PDF page
- 1.5 Glossary extraction: the defined terms table (term → definition → clause)

*Can I explain:* why does structure matter more than character counts for legal text? what breaks if page labels are wrong?

### Phase 2: Chunking
- 2.1 Clause-level child chunks + parent sections (parent-child retrieval)
- 2.2 Contextual prefix on every chunk ("CBUAE Credit Risk Regulation > Art. 3 > 3.16 Provisioning…")
- 2.3 Deduplication: exact (content hash) and near-duplicate (MinHash), plus idempotent re-ingestion
- 2.4 Chunk statistics report (size distribution, orphan chunks)

*Can I explain:* chunk size trade-offs; why search small chunks but give the model the larger parent; how dedup works.

### Phase 3: Baseline end-to-end (deliberately simple)
- 3.1 Embed + index into Qdrant (dense only) with payload indexes
- 3.2 Plain top-k retrieval
- 3.3 Generation with Claude: grounded prompt, answers must cite clause + page
- 3.4 CLI: `rag ask "..."`

*Can I explain:* what an embedding is; cosine similarity; what the prompt tells the model and why.

### Phase 4: Evaluation (before any optimisation)
- 4.1 Golden set: ~60 questions with the expected clause(s). Mix: single-fact, definition, cross-document,
  multi-hop, numeric/threshold, and **unanswerable** questions (multi-turn cases are added in 7.4)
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
- 6.3 Prompt-injection guardrails for uploaded documents; input/output validation
- 6.4 Answer format: short answer, supporting clauses, confidence

### Phase 7: Serving
- 7.1 FastAPI: `/ingest` (upload), `/ask` (streaming), `/health`
- 7.2 Caching: prompt caching for the system prompt; a result cache for repeated questions
- 7.3 Async ingestion job, file validation, size limits
- 7.4 Conversation memory, so follow-up questions work ("what about Islamic banks?" after a question on provisioning):
  - session store keyed by `session_id` (in memory first, then Redis or SQLite)
  - turn each follow-up into a standalone question using the chat history *before* retrieval, so search never
    sees "it" or "that rule"
  - keep the last N turns verbatim and summarise older ones, so the prompt stays small
  - remember which documents and clauses earlier answers cited, and filter or boost them on follow-ups
  - multi-turn cases in the golden set (follow-up, topic switch, a follow-up whose answer is not in the documents)

*Can I explain:* why rewrite the follow-up before retrieval instead of just sending the whole chat? where memory
lives and when it is cleared? how memory can make answers wrong (a stale topic carried into a new question)?

### Phase 8: Observability and feedback
- 8.1 Tracing for every request: retrieval, rerank, generation steps
- 8.2 Latency (p50/p95), tokens, cost per question
- 8.3 Thumbs up/down feedback stored and fed into the golden set

### Phase 9: Multiple documents and versions
- 9.1 Add the DFSA module + FATF Recommendations through the same pipeline
- 9.2 Versions / effective dates: answer "as of" a date, handle superseded rules
- 9.3 Cross-regulator comparison questions in the eval set

### Phase 10: Showcase
- 10.1 README: problem, architecture diagram, design decisions, eval results table (baseline → final)
- 10.2 Small demo UI (Streamlit) + short demo video/GIF
- 10.3 Write-up: "What actually moved the metrics" (blog post / LinkedIn)

## Today (session 1)

| # | Step | Commit |
|---|---|---|
| 1 | Project skeleton (0.1) + Qdrant compose file (0.2) + license policy (0.2b) | `chore: project skeleton` |
| 2 | Data manifest + script that splits the merged PDF (0.3) | `feat(data): source manifest and splitter` |
| 3 | Parser spike on the hard pages + ADR-001 (0.4) | `docs(adr): choose PDF parser` |

Each step: write the code → walk through it together → owner can answer the "can I explain" questions → owner commits.
