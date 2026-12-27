import json
import logging

from pdf_rag.logging import JsonFormatter, configure_logging


def test_json_formatter_includes_extra_fields():
    record = logging.makeLogRecord(
        {"name": "pdf_rag.test", "levelname": "INFO", "msg": "parsed %s pages", "args": (172,)}
    )
    record.doc_id = "c3-2024"
    out = json.loads(JsonFormatter().format(record))
    assert out["message"] == "parsed 172 pages"
    assert out["doc_id"] == "c3-2024"
    assert out["level"] == "INFO"


def test_configure_logging_is_idempotent():
    configure_logging()
    configure_logging()
    assert len(logging.getLogger().handlers) == 1
