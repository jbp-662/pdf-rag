"""Docling configurations for the parser spike (kept apart so compare.py runs without Docling)."""

from functools import cache
from pathlib import Path

from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import OcrAutoOptions, PdfPipelineOptions
from docling.document_converter import DocumentConverter, PdfFormatOption


@cache  # building a converter loads the layout/table models: do it once per configuration
def _converter(full_page_ocr: bool) -> DocumentConverter:
    options = PdfPipelineOptions(
        do_table_structure=True,
        do_ocr=True,
        ocr_options=OcrAutoOptions(force_full_page_ocr=full_page_ocr),
    )
    pdf_options = PdfFormatOption(pipeline_options=options)
    return DocumentConverter(format_options={InputFormat.PDF: pdf_options})


def _parse(path: Path, page: int, full_page_ocr: bool) -> str:
    result = _converter(full_page_ocr).convert(path, page_range=(page, page))
    return result.document.export_to_markdown()


def parse_docling(path: Path, page: int) -> str:
    """Layout model + table structure model; OCR only where there is no text layer (bitmaps)."""
    return _parse(path, page, full_page_ocr=False)


def parse_docling_full_ocr(path: Path, page: int) -> str:
    """Same, but OCR the whole page image, ignoring the text layer."""
    return _parse(path, page, full_page_ocr=True)


DOCLING_PARSERS = {"docling": parse_docling, "docling+full-ocr": parse_docling_full_ocr}
