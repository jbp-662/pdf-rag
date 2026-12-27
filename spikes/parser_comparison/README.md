# Spike: which PDF parser?

Throwaway code that answers one question. The decision is [ADR-001](../../docs/adr/001-pdf-parser.md).

```bash
uv sync --group spike                                              # Docling, pdfplumber, ONNX Runtime
uv run --group spike python spikes/parser_comparison/compare.py      # all parsers x all test pages
uv run --group spike python spikes/parser_comparison/targeted_ocr.py 2   # OCR only the vector-drawn words
```

Parser outputs are written to `output/<parser>/<case>.md` (gitignored, regenerate with the command above).

## Test pages

| Case | Page | Why it is hard |
|---|---|---|
| definitions | credit risk p. 2 | defined terms drawn as vector shapes, not text |
| website-nav | credit risk p. 1 | browser printout; headings stored out of reading order |
| toc | STR p. 2 | table of contents with dot leaders |
| simple-table | STR p. 28 | 2-column table with multi-line cells, page header and footer |
| complex-table | Digital ID p. 24 | 4-column table with footnotes |

## Results (2026-12-27, Apple Silicon, Docling 2.159.2)

```
case            parser                  checks   secs  failed
definitions     pypdf                    0/6     0.18  all 6 terms
definitions     pdfplumber               0/6     0.34  all 6 terms
definitions     pdfplumber+tables        0/6     0.35  all 6 terms
definitions     docling                  0/6    10.47  all 6 terms (includes ~10 s model load)
definitions     docling+full-ocr         6/6     4.85
website-nav     (all)                    1/1
toc             (all)                    1/1
simple-table    pypdf                    0/4     0.02  rows split, header and footer kept
simple-table    pdfplumber               0/4     0.06  rows split, header and footer kept
simple-table    pdfplumber+tables        2/4     0.06  header and footer kept
simple-table    docling                  4/4     0.50
simple-table    docling+full-ocr         4/4     2.77
complex-table   pypdf                    2/3     0.02  row 'Presence' split
complex-table   pdfplumber               2/3     0.07  row 'Presence' split
complex-table   pdfplumber+tables        3/3     0.08
complex-table   docling                  3/3     1.88
complex-table   docling+full-ocr         3/3     3.37
```

Things the checks don't show (from reading the outputs):

- **Full-page OCR damages good text:** "LFI" → "LFl", "1.2 Board" → "1.2Board", list numbers change style.
- **Docling puts headings in the right place** on the rulebook printout (pypdf reads them last on the page).
- **Targeted OCR** on p. 2 recovered all 11 terms. Leftover artefact: a doubled letter at a crop edge
  ("Counterparty y Credit Risk:").
