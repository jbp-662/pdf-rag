# ADR-001: PDF parser

- **Status:** accepted
- **Date:** 2026-12-27
- **Evidence:** [`spikes/parser_comparison/`](../../spikes/parser_comparison/README.md)

## Context

Every later step (chunking, citations, retrieval quality) depends on the text we pull out of the PDFs. Users
upload their own files ([ADR-002](002-upload-first.md)), so the parser must cope with whatever arrives. Our test
file, the CBUAE bundle, is a realistic messy upload and has three hard problems:

1. **Words drawn as shapes.** The credit-risk regulation (pp. 1–58) is a browser printout of the CBUAE online
   rulebook. On 30 of its 58 pages the bold words, including every defined term ("Bank:", "CCO:", ...), were
   saved as vector curves, not text. No text extractor can see them. Without the terms, a definition like
   "1.3 The Chief Credit Officer of an LFI ..." no longer says *what* it defines.
2. **Tables with multi-line cells** (STR timelines, Digital ID assurance levels). Plain text extraction
   interleaves the lines of neighbouring cells, so the timeline no longer sits next to its action.
3. **Page furniture and reading order.** Every AML page repeats "CBUAE Classification: Public" and
   "Page N of 46". In the rulebook printout, pypdf reads the section headings out of order (at the end of the page).

## Options compared

Five pages, one per problem type, with automatic checks ([results](../../spikes/parser_comparison/README.md)):

| Parser | Defined terms (6) | Tables: rows intact | Header/footer removed | Reading order | Speed (s/page) |
|---|---|---|---|---|---|
| pypdf | 0/6 | no | no | headings out of order | ~0.02 |
| pdfplumber | 0/6 | no | no | ok | ~0.1 |
| pdfplumber + table finder | 0/6 | yes | no | ok | ~0.1 |
| Docling (layout + TableFormer) | 0/6 | yes | **yes** | **ok, headings as headings** | ~0.5–2 |
| Docling + full-page OCR | **6/6** | yes | yes | ok | ~2–5 |
| Targeted OCR (only the shapes) | **11/11** on the page | n/a | n/a | n/a | ~1 per page with shapes |

Full-page OCR recovers the terms, but it also re-reads text that was already correct and breaks it:
"LFI" became "LFl" (lowercase L) and spaces disappeared ("1.2Board"). "LFI" appears hundreds of times and is
exactly the kind of token keyword search depends on, so full-page OCR makes good pages worse.

## Decision

0. **A page check runs first** and decides each page's path (good text, drawn as shapes, scanned, broken text,
   empty: see ADR-002).
1. **Docling is the main parser.** It is the only option that gets tables, page furniture, headings and
   reading order right without custom code, and its output (headings, lists, tables as structured items) is what
   Phase 1.3 needs to rebuild the article → clause tree.
2. **Text layer first, OCR only where the text layer is missing.** For pages with vector-drawn words, find the
   shape clusters (pdfplumber exposes curves and rectangles), OCR only those boxes with RapidOCR, and merge the
   words back into the text. Never full-page OCR on pages that have a usable text layer.
3. **Pages with no usable text layer** (scanned pages, or text that comes out as garbage; none in the current
   test set) go to full-page OCR, flagged with lower confidence in their metadata.
4. **pypdf stays** for splitting the test bundle (Phase 0.3) and for the fast first pass (ADR-002).
   **pdfplumber** stays for the page check and shape detection.
5. **RapidOCR runs on ONNX Runtime**, not on its PyTorch backend (see Consequences).

## Consequences

- **Heavier install:** Docling brings PyTorch; the environment grows to ~1.3 GB. Only the ingestion worker needs
  it; the question-answering API does not (Phase 7.3).
- **Slower ingestion:** ~0.5–2 s per page on Apple Silicon after a ~10 s model load, so all 172 pages take a few
  minutes, and the user is waiting. ADR-002 handles that: parsing runs in a background worker, and a fast pass
  makes the document searchable within seconds while Docling runs.
- **Model files must be safe to load.** Docling's automatic OCR choice first picked RapidOCR's PyTorch backend,
  whose model file uses the old pickle format. PyTorch refuses that by default, because loading a pickle can run
  arbitrary code. We did not switch the protection off; we installed ONNX Runtime so RapidOCR loads `.onnx` files,
  which hold only weights.
- **Targeted OCR is our own code** (Phase 1.1) and needs tests on its known artefacts (a repeated letter at a
  crop edge: "Counterparty y").
- **Licenses checked:** Docling MIT, docling-ibm-models MIT, layout model `docling-layout-heron` Apache-2.0,
  TableFormer weights CDLA-Permissive-2.0 / Apache-2.0, RapidOCR and its PP-OCR models Apache-2.0,
  ONNX Runtime MIT, PyTorch BSD-3-Clause. All pass the allow-list check.

## Not chosen, and why

- **Full-page OCR everywhere:** worse text on the 90% of pages that were fine.
- **Re-fetching the rulebook as HTML from the CBUAE website:** the cleanest source for the credit-risk
  regulation, but it only fixes one document, and the product has to handle PDFs as users upload them.
- **Asking the user for a better file:** the ingestion report suggests it, but we cannot depend on it.
- **Unstructured, PyMuPDF:** Unstructured overlaps with Docling; PyMuPDF is AGPL (see `THIRD_PARTY_LICENSES.md`).
