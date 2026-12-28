"""Spike: compare PDF parsers on the hardest pages of the CBUAE documents.

    uv run --group spike python spikes/parser_comparison/compare.py

Writes each parser's output per page to spikes/parser_comparison/output/ and prints a results table.
A spike is throwaway code that answers one question ("which parser?").
Its result is ADR-001, not this script.
"""

import logging
import re
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import pdfplumber
from pypdf import PdfReader

logging.disable(logging.WARNING)  # the CBUAE PDFs make every parser warn about broken references

DOCS = Path("data/raw/documents")
OUT = Path(__file__).parent / "output"


@dataclass
class Case:
    name: str
    file: str
    page: int  # 1-based page in the split document
    what: str
    # Checks: label -> function(text) -> bool
    checks: dict[str, Callable[[str], bool]]


def has_all(*needles: str) -> Callable[[str], bool]:
    """True if every needle appears, ignoring line breaks and repeated spaces."""
    return lambda text: all(n in " ".join(text.split()) for n in needles)


def same_line(a: str, b: str) -> Callable[[str], bool]:
    """True if a and b appear on one line: the table row was kept together."""
    return lambda text: any(a in line and b in line for line in text.splitlines())


def lacks(needle: str) -> Callable[[str], bool]:
    return lambda text: needle not in text


TERMS = ["Bank:", "Board:", "CCO:", "Central Bank:", "CEO:", "Counterparty Credit Risk:"]

CASES = [
    Case(
        "definitions",
        "cbuae-credit-risk-c3-2024.pdf",
        2,
        "Defined terms drawn as vector shapes, not text",
        {f"term '{t}'": has_all(t) for t in TERMS},
    ),
    Case(
        "website-nav",
        "cbuae-credit-risk-c3-2024.pdf",
        1,
        "Rulebook web page printout with menu text at the end",
        {"body text": has_all("minimum acceptable practices")},
    ),
    Case(
        "toc",
        "cbuae-aml-str-2022.pdf",
        2,
        "Table of contents with dot leaders",
        {"entries": has_all("Purpose", "Applicability")},
    ),
    Case(
        "simple-table",
        "cbuae-aml-str-2022.pdf",
        28,
        "2-column table, multi-line cells",
        {
            "row 1 kept together": same_line("Dispositioning of alert", "35 business days"),
            "row 3 kept together": same_line("continuing activity", "Upon filing"),
            "page header dropped": lacks("CBUAE Classification"),
            "page footer dropped": lacks("Page 28 of 46"),
        },
    ),
    Case(
        "complex-table",
        "cbuae-aml-digital-id-2022.pdf",
        24,
        "4-column table with footnotes",
        {
            "row 'Presence' kept together": same_line("Presence", "remote proofing is permitted"),
            "row 'Validation' kept together": same_line("Validation", "No validation"),
            "footnotes kept": has_all("NIST 800-63"),
        },
    ),
]


# ---- parsers: each takes (path, 1-based page) and returns text ----


def parse_pypdf(path: Path, page: int) -> str:
    return PdfReader(path).pages[page - 1].extract_text() or ""


def parse_pdfplumber(path: Path, page: int) -> str:
    with pdfplumber.open(path) as pdf:
        return pdf.pages[page - 1].extract_text() or ""


def parse_pdfplumber_tables(path: Path, page: int) -> str:
    """pdfplumber text with detected tables rendered as Markdown rows instead of loose lines."""
    with pdfplumber.open(path) as pdf:
        p = pdf.pages[page - 1]
        tables = p.find_tables()
        outside = p
        for t in tables:
            outside = outside.outside_bbox(t.bbox)
        parts = [outside.extract_text() or ""]
        for t in tables:
            for row in t.extract():
                cells = [re.sub(r"\s+", " ", c or "").strip() for c in row]
                parts.append("| " + " | ".join(cells) + " |")
        return "\n".join(parts)


PARSERS: dict[str, Callable[[Path, int], str]] = {
    "pypdf": parse_pypdf,
    "pdfplumber": parse_pdfplumber,
    "pdfplumber+tables": parse_pdfplumber_tables,
}

try:
    from docling_parsers import DOCLING_PARSERS  # defined next to this file

    PARSERS |= DOCLING_PARSERS
except ImportError as err:
    print(f"(Docling not available: {err})")


def main() -> None:
    results = []  # (case, parser, passed, total, seconds)
    for case in CASES:
        path = DOCS / case.file
        for name, parse in PARSERS.items():
            start = time.perf_counter()
            text = parse(path, case.page)
            seconds = time.perf_counter() - start
            out = OUT / name / f"{case.name}.md"
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_text(text, encoding="utf-8")
            passed = [label for label, check in case.checks.items() if check(text)]
            failed = [label for label in case.checks if label not in passed]
            results.append((case.name, name, len(passed), len(case.checks), seconds, failed))

    print(f"\n{'case':<15} {'parser':<22} {'checks':>7} {'secs':>6}  failed")
    for case_name, name, ok, total, secs, failed in results:
        print(f"{case_name:<15} {name:<22} {ok:>3}/{total:<3} {secs:>6.2f}  {', '.join(failed)}")


if __name__ == "__main__":
    main()
