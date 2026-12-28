# 01 · Data manifest and splitter

The CBUAE file is 4 documents glued into one 172-page PDF. If we index it as one document, every answer cites
"CBUAE Rulebook Risk, page 97", which says nothing about *which* rule, from *when*. This step makes each
document a first-class thing with its own id and metadata, before any parsing happens.

## Files

| File | What it does |
|---|---|
| `data/manifest.yaml` | The record of every source PDF: checksum, page count, and the documents inside with title, issuer, type, dates, page range |
| `src/pdf_rag/data/manifest.py` | Pydantic models that load and **validate** the manifest |
| `src/pdf_rag/data/split.py` | Checks the source file's SHA-256, then writes `data/raw/documents/<doc_id>.pdf` per document |
| `data/README.md` | Where to put the PDFs and how to add one |
| `tests/test_manifest.py`, `tests/test_split.py` | 15 tests: bad ranges, overlaps, duplicate ids, bad dates, typos, wrong checksum, wrong page count |

Also changed: text logs now show extra fields (`doc_id=... pages=58`). Before, local logs dropped them and
four lines all said just "wrote document".

## Ideas worth knowing

- **Manifest = data contract.** The metadata every chunk will carry later (title, issuer, dates, doc type)
  starts here, written once by a person and checked by code. It is in git; the PDFs are not.
- **Checksum before trusting page numbers.** Page ranges only make sense for one exact file. If someone
  re-downloads a slightly different PDF, the SHA-256 changes and the split stops, instead of silently
  putting page 59 of one document into another.
- **Validate at the boundary.** `extra="forbid"` turns a typo like `isued:` into an error instead of a
  silently missing date. Overlapping ranges, ranges past the last page and duplicate ids also fail at load time.
- **Partial dates are real.** The CDD/KYC guidance says only "October, 2025". So dates are `YYYY-MM-DD` or
  `YYYY-MM`. Inventing a day would be false precision in a compliance system.
- **`yaml.safe_load`, never `yaml.load`:** plain `load` can build arbitrary Python objects from YAML tags,
  which is a code-execution risk with files you didn't write.
- **Testing PDFs without real PDFs:** the split test builds a 6-page PDF where page *i* is (100 + *i*) points
  wide, so it can check that exactly the right pages landed in each output.
- **Re-runnable:** running `make split` twice gives the same result. Pipelines get re-run constantly, so every
  step should be safe to repeat (idempotent).

## Found in the data (for Phase 1)

- Pages 1–58 are a printout of the CBUAE online rulebook. Page 58 ends with website navigation (a link to the
  *next* regulation), which cleaning must remove. (Correction from step 3: the "Introduction / Scope / ..." text
  that pypdf shows at the end of page 1 is not navigation; those are real headings stored out of reading order.)
- The credit-risk document gives an effective date (30/11/2024) but no issue date, so `issued` is left empty.
- Source URLs are still TODO in the manifest: to be filled with the official links.

## Try it

```bash
# put the bundle at data/raw/bundles/cbuae-rulebook-risk.pdf first
make split
make test
```

## Can I explain?

1. Why split the bundle at all, instead of indexing one 172-page PDF?
2. What happens if someone replaces the bundle with a re-downloaded copy? Why is that the right behaviour?
3. What does `extra="forbid"` catch? Give an example.
4. Why are dates strings with a pattern, not Python `date` objects?
5. Why `safe_load`?
6. How does the split test know the right pages went into each file, when all pages are blank?
7. Which manifest fields will end up on every chunk, and which question types does each one help answer?
