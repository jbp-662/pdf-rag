"""Split each source PDF into one PDF per document, as described in data/manifest.yaml.

    uv run pdf-rag-split          (or: make split)

Input:  data/raw/<source.file>          e.g. data/raw/bundles/cbuae-rulebook-risk.pdf
Output: data/raw/documents/<doc.id>.pdf

Safe to run again: outputs are simply rewritten. The source file's SHA-256 is checked first, so we
never split a different file than the one the manifest describes (wrong page ranges, silently).
"""

import hashlib
import logging
import sys
from pathlib import Path

from pypdf import PdfReader, PdfWriter

from pdf_rag.config import get_settings
from pdf_rag.data.manifest import Source, load_manifest
from pdf_rag.logging import configure_logging

log = logging.getLogger(__name__)


class SourceMismatchError(Exception):
    """The file on disk is not the file the manifest describes."""


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):  # 1 MiB at a time, not the whole file
            digest.update(block)
    return digest.hexdigest()


def split_source(source: Source, raw_dir: Path, out_dir: Path) -> list[Path]:
    path = raw_dir / source.file
    if not path.exists():
        raise FileNotFoundError(f"{path} not found: see data/README.md for where to put it")

    actual = sha256_of(path)
    if actual != source.sha256:
        raise SourceMismatchError(f"{path}: sha256 is {actual}, manifest expects {source.sha256}")

    reader = PdfReader(path)
    if len(reader.pages) != source.page_count:
        raise SourceMismatchError(
            f"{path}: has {len(reader.pages)} pages, manifest expects {source.page_count}"
        )

    if gaps := source.uncovered_pages():
        log.warning("pages not in any document", extra={"file": source.file, "pages": gaps})

    out_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for doc in source.documents:
        writer = PdfWriter()
        for index in range(doc.pages[0] - 1, doc.pages[1]):  # manifest is 1-based, pypdf 0-based
            writer.add_page(reader.pages[index])
        writer.add_metadata({"/Title": doc.title, "/Subject": doc.id})
        out = out_dir / f"{doc.id}.pdf"
        with out.open("wb") as f:
            writer.write(f)
        log.info(
            "wrote document",
            extra={"doc_id": doc.id, "pages": doc.page_count, "path": str(out)},
        )
        written.append(out)
    return written


def main() -> int:
    settings = get_settings()
    configure_logging(settings.log_level, settings.log_json)
    # The CBUAE bundle has broken internal references; pypdf repairs them but warns on each one.
    logging.getLogger("pypdf").setLevel(logging.ERROR)

    manifest = load_manifest(settings.data_dir / "manifest.yaml")
    out_dir = settings.raw_dir / "documents"
    try:
        for source in manifest.sources:
            split_source(source, settings.raw_dir, out_dir)
    except (FileNotFoundError, SourceMismatchError) as err:
        log.error(str(err))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
