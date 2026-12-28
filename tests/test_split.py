import pytest
from pypdf import PdfReader, PdfWriter

from pdf_rag.data.manifest import Source
from pdf_rag.data.split import SourceMismatchError, sha256_of, split_source


@pytest.fixture
def bundle(tmp_path):
    """A 6-page PDF whose page i is (100 + i) points wide, so we can tell pages apart."""
    writer = PdfWriter()
    for i in range(1, 7):
        writer.add_blank_page(width=100 + i, height=200)
    path = tmp_path / "raw" / "bundle.pdf"
    path.parent.mkdir()
    with path.open("wb") as f:
        writer.write(f)
    return path


def doc(id, pages):
    return {"id": id, "title": id.title(), "issuer": "X", "doc_type": "guidance", "pages": pages}


def make_source(bundle, **overrides):
    data = {
        "file": "bundle.pdf",
        "sha256": sha256_of(bundle),
        "page_count": 6,
        "documents": [doc("first", [1, 2]), doc("second", [3, 6])],
    } | overrides
    return Source.model_validate(data)


def widths(path):
    return [int(page.mediabox.width) for page in PdfReader(path).pages]


def test_split_writes_the_right_pages(bundle, tmp_path):
    out = split_source(make_source(bundle), bundle.parent, tmp_path / "out")
    assert [p.name for p in out] == ["first.pdf", "second.pdf"]
    assert widths(out[0]) == [101, 102]
    assert widths(out[1]) == [103, 104, 105, 106]
    assert PdfReader(out[1]).metadata["/Subject"] == "second"


def test_wrong_checksum_is_refused(bundle, tmp_path):
    source = make_source(bundle, sha256="f" * 64)
    with pytest.raises(SourceMismatchError, match="sha256"):
        split_source(source, bundle.parent, tmp_path / "out")
    assert not (tmp_path / "out").exists()  # nothing written


def test_wrong_page_count_is_refused(bundle, tmp_path):
    with pytest.raises(SourceMismatchError, match="pages"):
        split_source(make_source(bundle, page_count=7), bundle.parent, tmp_path / "out")


def test_missing_file(bundle, tmp_path):
    with pytest.raises(FileNotFoundError, match="data/README.md"):
        split_source(make_source(bundle, file="nope.pdf"), bundle.parent, tmp_path / "out")
