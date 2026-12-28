# ADR-002: Build for uploaded documents

- **Status:** accepted
- **Date:** 2026-12-27
- **Related:** [ADR-001](001-pdf-parser.md) (parser), [roadmap](../ROADMAP.md) phases 1 and 7

## Context

The product is: a user uploads a PDF and, a few moments later, asks questions about it. That changes three
things compared with a RAG over a fixed set of documents:

1. **We cannot choose the files.** Users upload what they have: browser printouts, scans, several documents
   merged into one file. Our own test file shows it: 30 of 58 credit-risk pages have their bold words saved as
   drawn shapes (ADR-001), and the file holds 4 documents. A user usually cannot go back and find a cleaner
   original, so the system must cope and say how well it coped.
2. **Ingestion is now something the user waits for.** With a fixed library it runs once, offline. Here it runs
   while the user waits. Docling takes ~0.5–2 s per page, so a 172-page file takes a few minutes.
3. **Many users, private files.** One user's documents must never show up in another user's answers.

## Options

| Question | Options | Chosen |
|---|---|---|
| What does the system search? | a fixed library · only uploads · both | **only uploads**; the CBUAE files become the test set |
| When does parsing run? | inside the upload request · a background job | **a background job** in a separate worker |
| What does the user get first? | wait for the full parse · a fast pass first, then the full parse | **fast pass first** |
| How are users kept apart? | a collection per user · one collection, every chunk tagged with its owner | **one collection with an owner tag**, as Qdrant's multitenancy guidance suggests for many small tenants (to verify in Phase 3) |

## Decision

1. **Only uploads.** The repo ships no built-in library. The CBUAE files are test documents, and
   `data/manifest.yaml` is the ground truth for them: where each document starts, its title and dates.
2. **Check every page before parsing it.** A cheap check (~0.1 s per page) labels each page and picks its path:

   | Page type | Signal | Path | Confidence |
   |---|---|---|---|
   | good text | normal fonts, many characters | Docling | high |
   | drawn as shapes | many letter-sized curves | Docling + targeted OCR on those regions | high, OCR'd words marked |
   | scanned | almost no characters, one large image | full-page OCR | low |
   | broken text | characters present but unreadable, e.g. `(cid:123)` | full-page OCR | low |
   | empty | nothing on the page | skip | — |

3. **Two passes.** A fast pass (pypdf text + keyword search) makes the document searchable within seconds. The full
   pass (Docling + OCR) then replaces those chunks page by page. Every chunk records which pass produced it.
4. **Parsing runs in a separate worker** with time and memory limits. Only the worker holds Docling, PyTorch and
   the OCR models; the question-answering API stays small and fast.
5. **Find the documents inside one upload** (page numbering that restarts, title pages), and let the user confirm.
   The detector must find the manifest's 4 starts in the CBUAE file.
6. **Report back to the user:** pages, documents found, pages read by OCR, unreadable pages, and a tip when the file
   looks like a printout or a scan.
7. **Every chunk carries `owner_id`.** The search function cannot be called without an owner, and a CI test proves
   that user B never retrieves user A's chunks. Deleting a document removes the file, its chunks and its cache
   entries.
8. **Duplicate uploads are detected per user**, by the file's sha256. Not across users: reusing another user's
   index would reveal that someone else uploaded the same file.
9. **Uploaded text is untrusted.** A PDF can hide instructions ("ignore your rules…") in white or tiny text, so
   chunks are always passed to the model as data, never as instructions (Phase 6.3).
10. **Upload checks:** the file must really be a PDF, within size and page limits; password-protected files are
    rejected with a clear message.

## Consequences

- **More moving parts:** a worker, job status, `POST`/`GET`/`DELETE /documents`. Phase 7 picks the job queue
  in its own ADR.
- **Answers can change** when the full pass replaces the fast-pass chunks. Answers say when they come from the
  fast pass, and the eval scores the full-pass output.
- **Targeted OCR stays in Phase 1.** It is not optional: users will upload files like ours.
- **New numbers to watch (Phase 8):** time from upload to first answer, ingestion time per page, share of pages
  needing OCR. Targets are set after the first measurements, not guessed now.
- **The splitter and manifest from Phase 0.3 stay,** as tools for the test set, not as the product's ingestion.

## Open questions

- Which job queue (Phase 7)?
- How long are uploads kept, and where are the original files stored?
- Auth beyond one API key per user.
