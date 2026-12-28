# Third-party licenses

This repository is MIT-licensed. Every dependency and model must be compatible with that.

## Policy

- **Allowed:** MIT, BSD (2/3-clause), Apache-2.0, ISC, PSF, PostgreSQL, MPL-2.0 (file-level copyleft, used unmodified).
- **Not allowed:** GPL, AGPL, LGPL; source-available licenses (Elastic License, BSL/BUSL, SSPL, Commons Clause);
  model weights under non-commercial terms (e.g. CC-BY-NC).
- **Before adding a package:** read its current LICENSE file, add a row below, and run `make licenses`.
- **CI** runs `scripts/check_licenses.sh` on every push. It is an allow list: any runtime dependency whose license is not clearly permissive (including UNKNOWN) fails the build until a person reviews it.

## Runtime dependencies

| Package | Used for | License | Added in |
|---|---|---|---|
| pydantic-settings | typed configuration | MIT | 0.1 |
| pydantic (via pydantic-settings) | data validation | MIT | 0.1 |
| pypdf | splitting PDFs into documents | BSD-3-Clause | 0.3 |
| PyYAML | reading `data/manifest.yaml` | MIT | 0.3 |

Smaller transitive dependencies (python-dotenv BSD-3-Clause, typing_extensions PSF-2.0, annotated-types MIT, ...)
are listed in full by `make licenses`.

## Dev-only tools (not shipped)

| Package | Used for | License |
|---|---|---|
| pytest | tests | MIT |
| ruff | lint + format | MIT |
| pip-licenses | license check | MIT |

## Spike-only (`spike` group, becomes runtime in Phase 1 per ADR-001)

| Package | Used for | License |
|---|---|---|
| docling (+ docling-core, docling-parse, docling-ibm-models) | layout-aware parsing | MIT |
| torch | runs Docling's models | BSD-3-Clause |
| pdfplumber | shape detection for targeted OCR | MIT |
| rapidocr | OCR | Apache-2.0 |
| onnxruntime | runs the OCR models (safe file format) | MIT |

## Services and models

| Name | Used for | License | Added in |
|---|---|---|---|
| Qdrant (Docker image `qdrant/qdrant`) | vector database | Apache-2.0 | 0.2 |
| `docling-project/docling-layout-heron` | layout detection | Apache-2.0 | 0.4 (spike) |
| `docling-project/docling-models` (TableFormer) | table structure | CDLA-Permissive-2.0 / Apache-2.0 | 0.4 (spike) |
| PP-OCRv6 det/rec, PP-OCR cls (bundled in rapidocr) | OCR | Apache-2.0 | 0.4 (spike) |

## Considered and rejected

| Name | Why |
|---|---|
| PyMuPDF | AGPL-3.0 (or paid commercial license) |
| Arize Phoenix | Elastic License 2.0 (source-available, not open source) |
