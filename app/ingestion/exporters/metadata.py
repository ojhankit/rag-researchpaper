"""Exporter responsible for writing document metadata to disk.

This module builds a validated DocumentMetadata instance from a
ConvertedDocument and serializes it to `metadata.json` using orjson.
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

import orjson

from app.ingestion.exceptions import ExportError
from app.ingestion.models import ConvertedDocument, DocumentMetadata
from app.utils.logger import get_logger

logger = get_logger()

METADATA_FILENAME = "metadata.json"


class MetadataExporter:
    """Builds and writes a DocumentMetadata record to `metadata.json`."""

    def export(self, document: ConvertedDocument, output_dir: Path) -> Path:
        """Write document metadata to `output_dir/metadata.json`.

        Args:
            document: The converted document to extract metadata from.
            output_dir: Directory the metadata file is written into.
                Created if it does not already exist.

        Returns:
            Path to the written metadata file.

        Raises:
            ExportError: If the metadata file cannot be written.
        """
        output_dir.mkdir(parents=True, exist_ok=True)
        metadata = self._build_metadata(document)
        target_path = output_dir / METADATA_FILENAME

        try:
            payload = orjson.dumps(metadata.model_dump(mode="json"), option=orjson.OPT_INDENT_2)
            with target_path.open("wb") as handle:
                handle.write(payload)
        except OSError as exc:
            raise ExportError(f"Failed to write metadata to '{target_path}': {exc}") from exc

        logger.info("Exported metadata to {}", target_path)
        return target_path

    @staticmethod
    def _build_metadata(document: ConvertedDocument) -> DocumentMetadata:
        """Construct a validated DocumentMetadata instance from a ConvertedDocument.

        Args:
            document: The converted document to summarize.

        Returns:
            A validated DocumentMetadata instance.
        """
        return DocumentMetadata(
            filename=document.source_path.name,
            title=document.title,
            authors=document.authors,
            page_count=document.page_count,
            num_figures=len(document.figures),
            num_tables=len(document.tables),
            processed_at=datetime.now(UTC),
            source_path=str(document.source_path),
        )