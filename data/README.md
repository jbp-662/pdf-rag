# Data

Source PDFs are **not committed** to git (`data/raw/` is gitignored). They are public regulator documents,
but they are large binaries and their terms belong to the publishers. What *is* committed is
[`manifest.yaml`](manifest.yaml): what each file is, its checksum, and the metadata of every document inside it.

## Setup

1. Put the CBUAE bundle at `data/raw/bundles/cbuae-rulebook-risk.pdf`.
2. Run `make split`. It checks the file's SHA-256 against the manifest, then writes one PDF per document:

```
data/raw/
├── bundles/cbuae-rulebook-risk.pdf          # input: 4 documents, 172 pages
└── documents/
    ├── cbuae-credit-risk-c3-2024.pdf        # pp. 1–58
    ├── cbuae-aml-digital-id-2022.pdf        # pp. 59–84
    ├── cbuae-aml-str-2022.pdf               # pp. 85–130
    └── cbuae-aml-cdd-kyc-2025.pdf           # pp. 131–172
```

If the checksum does not match, the split stops: a different file would make every page range wrong.

## Adding a document

Add a `sources` entry to `manifest.yaml` (get the checksum with `shasum -a 256 <file>`), run `make split`,
and `make test` (a test checks that the manifest is valid and covers every page).
