"""Typed model of data/manifest.yaml.

Loading the manifest validates it: a typo in a page range or a duplicate document id fails here,
before any PDF is touched. Every chunk we index later carries metadata that starts in this file.
"""

from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

# YYYY-MM-DD, or YYYY-MM when a document only states the month.
DATE_PATTERN = r"^\d{4}-(0[1-9]|1[0-2])(-(0[1-9]|[12]\d|3[01]))?$"


class Document(BaseModel):
    """One logical document (a regulation, a guidance note, ...)."""

    model_config = ConfigDict(extra="forbid")  # an unknown key is almost always a typo

    # lowercase-with-dashes, so it is safe as a filename and in URLs
    id: str = Field(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")
    title: str
    issuer: str
    doc_type: Literal["regulation", "standard", "guidance", "notice", "other"]
    reference: str | None = None
    issued: str | None = Field(default=None, pattern=DATE_PATTERN)
    effective: str | None = Field(default=None, pattern=DATE_PATTERN)
    pages: tuple[int, int]  # first and last PDF page, 1-based, inclusive
    source_url: str | None = None

    @field_validator("pages")
    @classmethod
    def _valid_range(cls, pages: tuple[int, int]) -> tuple[int, int]:
        first, last = pages
        if first < 1 or last < first:
            raise ValueError(f"invalid page range {pages}: need 1 <= first <= last")
        return pages

    @property
    def page_count(self) -> int:
        return self.pages[1] - self.pages[0] + 1


class Source(BaseModel):
    """One PDF file on disk, holding one or more documents."""

    model_config = ConfigDict(extra="forbid")

    file: str  # relative to data/raw/
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    page_count: int = Field(gt=0)
    note: str | None = None
    documents: list[Document] = Field(min_length=1)

    @model_validator(mode="after")
    def _ranges_fit_and_do_not_overlap(self) -> "Source":
        ordered = sorted(self.documents, key=lambda d: d.pages[0])
        for doc in ordered:
            if doc.pages[1] > self.page_count:
                raise ValueError(
                    f"{doc.id}: pages {doc.pages} go past the end of {self.file} "
                    f"({self.page_count} pages)"
                )
        for prev, cur in zip(ordered, ordered[1:], strict=False):
            if cur.pages[0] <= prev.pages[1]:
                raise ValueError(f"{prev.id} {prev.pages} overlaps {cur.id} {cur.pages}")
        return self

    def uncovered_pages(self) -> list[int]:
        """PDF pages that belong to no document: usually a mistake worth a warning."""
        covered = {p for d in self.documents for p in range(d.pages[0], d.pages[1] + 1)}
        return [p for p in range(1, self.page_count + 1) if p not in covered]


class Manifest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sources: list[Source]

    @model_validator(mode="after")
    def _unique_document_ids(self) -> "Manifest":
        seen: set[str] = set()
        for doc in self.documents:
            if doc.id in seen:
                raise ValueError(f"duplicate document id: {doc.id}")
            seen.add(doc.id)
        return self

    @property
    def documents(self) -> list[Document]:
        return [doc for source in self.sources for doc in source.documents]


def load_manifest(path: Path) -> Manifest:
    with path.open(encoding="utf-8") as f:
        return Manifest.model_validate(yaml.safe_load(f))  # safe_load: never runs YAML tags as code
