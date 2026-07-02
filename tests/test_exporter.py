"""Unit tests for MarkdownExporter, MetadataExporter, and AssetsExporter."""

from __future__ import annotations

from pathlib import Path

import orjson
import pytest

from app.ingestion.exceptions import ExportError
from app.ingestion.exporters.assets import AssetsExporter
from app.ingestion.exporters.markdown import MarkdownExporter
from app.ingestion.exporters.metadata import MetadataExporter
from app.ingestion.models import ConvertedDocument, Figure, Table


@pytest.fixture
def converted_document(tmp_path: Path) -> ConvertedDocument:
    """A ConvertedDocument with one figure and one table for export tests."""
    return ConvertedDocument(
        source_path=tmp_path / "paper.pdf",
        markdown="# My Paper\n\nSome content.",
        title="My Paper",
        authors=["Ada Lovelace"],
        page_count=5,
        figures=[Figure(identifier="figure-1", image_bytes=b"\x89PNG fake", caption="Diagram")],
        tables=[Table(identifier="table-1", data="| x | y |", caption="Results")],
    )


class TestMarkdownExporter:
    def test_writes_markdown_file(self, tmp_path: Path, converted_document: ConvertedDocument) -> None:
        exporter = MarkdownExporter()
        output_dir = tmp_path / "out"

        target_path = exporter.export(converted_document, output_dir)

        assert target_path == output_dir / "paper.md"
        assert target_path.read_text(encoding="utf-8") == converted_document.markdown

    def test_creates_output_directory(
        self, tmp_path: Path, converted_document: ConvertedDocument
    ) -> None:
        exporter = MarkdownExporter()
        output_dir = tmp_path / "nested" / "out"

        exporter.export(converted_document, output_dir)

        assert output_dir.exists()


class TestMetadataExporter:
    def test_writes_valid_json(self, tmp_path: Path, converted_document: ConvertedDocument) -> None:
        exporter = MetadataExporter()
        output_dir = tmp_path / "out"

        target_path = exporter.export(converted_document, output_dir)
        payload = orjson.loads(target_path.read_bytes())

        assert payload["filename"] == "paper.pdf"
        assert payload["title"] == "My Paper"
        assert payload["authors"] == ["Ada Lovelace"]
        assert payload["page_count"] == 5
        assert payload["num_figures"] == 1
        assert payload["num_tables"] == 1
        assert "processed_at" in payload


class TestAssetsExporter:
    def test_writes_figures_and_tables(
        self, tmp_path: Path, converted_document: ConvertedDocument
    ) -> None:
        exporter = AssetsExporter()
        output_dir = tmp_path / "out"

        figure_paths, table_paths = exporter.export(converted_document, output_dir)

        assert figure_paths == [output_dir / "figures" / "figure-1.png"]
        assert table_paths == [output_dir / "tables" / "table-1.md"]
        assert figure_paths[0].read_bytes() == b"\x89PNG fake"
        assert table_paths[0].read_text(encoding="utf-8") == "| x | y |"

    def test_skips_figures_with_no_image_bytes(self, tmp_path: Path) -> None:
        document = ConvertedDocument(
            source_path=tmp_path / "paper.pdf",
            markdown="",
            title=None,
            figures=[Figure(identifier="figure-1", image_bytes=b"")],
        )
        exporter = AssetsExporter()

        figure_paths, _ = exporter.export(document, tmp_path / "out")

        assert figure_paths == []

    def test_refuses_to_overwrite_by_default(
        self, tmp_path: Path, converted_document: ConvertedDocument
    ) -> None:
        exporter = AssetsExporter()
        output_dir = tmp_path / "out"
        exporter.export(converted_document, output_dir)

        with pytest.raises(ExportError, match="Refusing to overwrite"):
            exporter.export(converted_document, output_dir, overwrite=False)

    def test_overwrite_flag_allows_rewrite(
        self, tmp_path: Path, converted_document: ConvertedDocument
    ) -> None:
        exporter = AssetsExporter()
        output_dir = tmp_path / "out"
        exporter.export(converted_document, output_dir)

        figure_paths, table_paths = exporter.export(converted_document, output_dir, overwrite=True)

        assert figure_paths[0].exists()
        assert table_paths[0].exists()