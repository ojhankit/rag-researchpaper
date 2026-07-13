"""Unit tests for IngestionPipeline.

The converter, cleaner, chunker, and each exporter are mocked so these tests verify
only orchestration order and wiring, never real conversion or file I/O logic.
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, call

import pytest

from app.ingestion.exceptions import ValidationError
from app.ingestion.models import ConvertedDocument
from app.ingestion.pipeline import IngestionPipeline


@pytest.fixture
def converted_document(tmp_path: Path) -> ConvertedDocument:
    return ConvertedDocument(
        source_path=tmp_path / "paper.pdf",
        markdown="# Paper",
        title="Paper",
    )


@pytest.fixture
def pipeline_components(converted_document: ConvertedDocument) -> dict[str, MagicMock]:
    converter = MagicMock()
    converter.convert.return_value = converted_document

    markdown_exporter = MagicMock()
    metadata_exporter = MagicMock()
    assets_exporter = MagicMock()
    assets_exporter.export.return_value = ([], [])

    markdown_cleaner = MagicMock()
    markdown_cleaner.clean.return_value = "# Cleaned Paper"

    chunker = MagicMock()
    chunker.chunk_document.return_value = []

    return {
        "converter": converter,
        "markdown_exporter": markdown_exporter,
        "metadata_exporter": metadata_exporter,
        "assets_exporter": assets_exporter,
        "markdown_cleaner": markdown_cleaner,
        "chunker": chunker,
    }


def _build_pipeline(components: dict[str, MagicMock]) -> IngestionPipeline:
    return IngestionPipeline(
        converter=components["converter"],
        markdown_exporter=components["markdown_exporter"],
        metadata_exporter=components["metadata_exporter"],
        assets_exporter=components["assets_exporter"],
        markdown_cleaner=components["markdown_cleaner"],
        chunker=components["chunker"],
    )


class TestIngestionPipeline:
    def test_calls_components_in_order(
        self,
        tmp_path: Path,
        pipeline_components: dict[str, MagicMock],
        converted_document: ConvertedDocument,
    ) -> None:
        manager = MagicMock()
        manager.attach_mock(pipeline_components["converter"], "converter")
        manager.attach_mock(pipeline_components["markdown_cleaner"], "markdown_cleaner")
        manager.attach_mock(pipeline_components["markdown_exporter"], "markdown_exporter")
        manager.attach_mock(pipeline_components["metadata_exporter"], "metadata_exporter")
        manager.attach_mock(pipeline_components["assets_exporter"], "assets_exporter")
        manager.attach_mock(pipeline_components["chunker"], "chunker")

        pipeline = _build_pipeline(pipeline_components)
        source_path = tmp_path / "paper.pdf"

        pipeline.run(source_path, tmp_path / "output")

        expected_order = [
            call.converter.validate(source_path),
            call.converter.convert(source_path),
            call.markdown_cleaner.clean("# Paper"),
            call.markdown_exporter.export(converted_document, tmp_path / "output" / "paper"),
            call.metadata_exporter.export(converted_document, tmp_path / "output" / "paper"),
            call.assets_exporter.export(
                converted_document, tmp_path / "output" / "paper", overwrite=False
            ),
            call.chunker.chunk_document(
                markdown_text="# Cleaned Paper",
                source_path=str(source_path),
                title="Paper",
                authors=[],
            ),
        ]
        assert manager.mock_calls == expected_order

    def test_returns_ingestion_result_with_expected_paths(
        self, tmp_path: Path, pipeline_components: dict[str, MagicMock]
    ) -> None:
        pipeline_components["markdown_exporter"].export.return_value = tmp_path / "output/paper/paper.md"
        pipeline_components["metadata_exporter"].export.return_value = (
            tmp_path / "output/paper/metadata.json"
        )
        pipeline = _build_pipeline(pipeline_components)
        source_path = tmp_path / "paper.pdf"

        result = pipeline.run(source_path, tmp_path / "output")

        assert result.source_path == source_path
        assert result.output_dir == tmp_path / "output" / "paper"
        assert result.markdown_path == tmp_path / "output/paper/paper.md"
        assert result.metadata_path == tmp_path / "output/paper/metadata.json"
        assert result.chunks_path == tmp_path / "output/paper/chunks.jsonl"

    def test_propagates_validation_error_without_calling_convert(
        self, tmp_path: Path, pipeline_components: dict[str, MagicMock]
    ) -> None:
        pipeline_components["converter"].validate.side_effect = ValidationError("bad file")
        pipeline = _build_pipeline(pipeline_components)

        with pytest.raises(ValidationError, match="bad file"):
            pipeline.run(tmp_path / "paper.pdf", tmp_path / "output")

        pipeline_components["converter"].convert.assert_not_called()
        pipeline_components["markdown_cleaner"].clean.assert_not_called()
        pipeline_components["markdown_exporter"].export.assert_not_called()

    def test_output_dir_named_after_source_stem(
        self, tmp_path: Path, pipeline_components: dict[str, MagicMock]
    ) -> None:
        pipeline = _build_pipeline(pipeline_components)
        source_path = tmp_path / "2024.09876-attention.pdf"

        result = pipeline.run(source_path, tmp_path / "output")

        assert result.output_dir == tmp_path / "output" / "2024.09876-attention"