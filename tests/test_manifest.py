from pathlib import Path

import pytest
from pydantic import ValidationError

from pdf_rag.data.manifest import Manifest, load_manifest

REPO_MANIFEST = Path(__file__).parents[1] / "data" / "manifest.yaml"


def make_manifest(*docs, page_count=10):
    return {
        "sources": [
            {"file": "x.pdf", "sha256": "0" * 64, "page_count": page_count, "documents": list(docs)}
        ]
    }


def doc(id, pages, **extra):
    base = {"id": id, "title": id, "issuer": "CBUAE", "doc_type": "guidance", "pages": pages}
    return base | extra


def test_valid_manifest():
    m = Manifest.model_validate(make_manifest(doc("a", [1, 4]), doc("b", [5, 10])))
    assert [d.id for d in m.documents] == ["a", "b"]
    assert m.sources[0].uncovered_pages() == []


def test_overlapping_ranges_rejected():
    with pytest.raises(ValidationError, match="overlaps"):
        Manifest.model_validate(make_manifest(doc("a", [1, 5]), doc("b", [5, 10])))


def test_range_past_end_rejected():
    with pytest.raises(ValidationError, match="past the end"):
        Manifest.model_validate(make_manifest(doc("a", [1, 11])))


def test_reversed_range_rejected():
    with pytest.raises(ValidationError, match="invalid page range"):
        Manifest.model_validate(make_manifest(doc("a", [5, 2])))


def test_duplicate_ids_rejected():
    with pytest.raises(ValidationError, match="duplicate document id"):
        Manifest.model_validate(make_manifest(doc("a", [1, 2]), doc("a", [3, 4])))


@pytest.mark.parametrize("bad", ["2022-13-01", "31/10/2022", "2022"])
def test_bad_dates_rejected(bad):
    with pytest.raises(ValidationError):
        Manifest.model_validate(make_manifest(doc("a", [1, 2], issued=bad)))


def test_unknown_key_rejected():
    with pytest.raises(ValidationError):
        Manifest.model_validate(make_manifest(doc("a", [1, 2], isued="2022-10-31")))


def test_gaps_are_reported():
    m = Manifest.model_validate(make_manifest(doc("a", [1, 3]), doc("b", [6, 10])))
    assert m.sources[0].uncovered_pages() == [4, 5]


def test_repo_manifest_is_valid_and_covers_every_page():
    m = load_manifest(REPO_MANIFEST)
    assert len(m.documents) == 4
    assert all(s.uncovered_pages() == [] for s in m.sources)
