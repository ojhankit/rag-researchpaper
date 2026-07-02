"""Unit tests for DoclingConverter.

The underlying Docling engine is always mocked so tests run fast and never
require downloading conversion models.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from app.ingestion.converters.docling_converter import DoclingConverter
from app.ingestion.exceptions import ConversionError, ValidationError


@pytest.fixture
def pdf_file(tmp_path: Path) -> Path:
    """Create a minimal, non-empty file with a .pdf extension."""
    path = tmp_path / "paper.pdf"
    path.write_bytes(b"%PDF-1.4 fake content")
    return path


def _make_docling_document(markdown: str = "# Title\n\nBody text.") -> SimpleNamespace:
    """Build a stand-in object mimicking the Docling document API surface."""
    return SimpleNamespace(
        export_to_markdown=lambda: markdown,
        origin=SimpleNamespace(filename="Attention Is All You Need"),
        name="paper",
        document_metadata=SimpleNamespace(authors=["Alice", "Bob"]),
        pages=[SimpleNamespace(), SimpleNamespace()],
        pictures=[],
        tables=[],
        texts=[SimpleNamespace(), SimpleNamespace(), SimpleNamespace()],
    )


class TestValidate:
    def test_raises_when_file_missing(self, tmp_path: Path) -> None:
        converter = DoclingConverter(engine=MagicMock())
        missing = tmp_path / "missing.pdf"

        with pytest.raises(ValidationError, match="does not exist"):
            converter.validate(missing)

    def test_raises_when_not_a_pdf(self, tmp_path: Path) -> None:
        converter = DoclingConverter(engine=MagicMock())
        text_file = tmp_path / "notes.txt"
        text_file.write_text("hello")

        with pytest.raises(ValidationError, match="Unsupported file extension"):
            converter.validate(text_file)

    def test_raises_when_file_empty(self, tmp_path: Path) -> None:
        converter = DoclingConverter(engine=MagicMock())
        empty_pdf = tmp_path / "empty.pdf"
        empty_pdf.write_bytes(b"")

        with pytest.raises(ValidationError, match="empty"):
            converter.validate(empty_pdf)

    def test_passes_for_valid_pdf(self, pdf_file: Path) -> None:
        converter = DoclingConverter(engine=MagicMock())
        converter.validate(pdf_file)  # should not raise


class TestConvert:
    def test_returns_converted_document(self, pdf_file: Path) -> None:
        engine = MagicMock()
        engine.convert.return_value = SimpleNamespace(document=_make_docling_document())
        converter = DoclingConverter(engine=engine)

        result = converter.convert(pdf_file)

        assert result.source_path == pdf_file
        assert result.markdown == "# Title\n\nBody text."
        assert result.title == "Attention Is All You Need"
        assert result.authors == ["Alice", "Bob"]
        assert result.page_count == 2
        assert result.figures == []
        assert result.tables == []
        engine.convert.assert_called_once_with(str(pdf_file))

    def test_wraps_engine_failure_in_conversion_error(self, pdf_file: Path) -> None:
        engine = MagicMock()
        engine.convert.side_effect = RuntimeError("boom")
        converter = DoclingConverter(engine=engine)

        with pytest.raises(ConversionError, match="boom"):
            converter.convert(pdf_file)

    def test_extracts_tables_via_export_to_markdown(self, pdf_file: Path) -> None:
        table = SimpleNamespace(export_to_markdown=lambda: "| a | b |", caption_text="Results")
        document = _make_docling_document()
        document.tables = [table]
        engine = MagicMock()
        engine.convert.return_value = SimpleNamespace(document=document)
        converter = DoclingConverter(engine=engine)

        result = converter.convert(pdf_file)

        assert len(result.tables) == 1
        assert result.tables[0].data == "| a | b |"
        assert result.tables[0].caption == "Results"
        assert result.tables[0].identifier == "table-1"

    def test_missing_optional_metadata_degrades_gracefully(self, pdf_file: Path) -> None:
        document = SimpleNamespace(export_to_markdown=lambda: "content")
        engine = MagicMock()
        engine.convert.return_value = SimpleNamespace(document=document)
        converter = DoclingConverter(engine=engine)

        result = converter.convert(pdf_file)

        assert result.title is None
        assert result.authors == []
        assert result.page_count == 0
        assert result.figures == []
        assert result.tables == []