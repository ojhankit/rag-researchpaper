"""Exporter responsible for writing a document's markdown content to disk.

This module has a single responsibility: take the markdown already present
on a ConvertedDocument and write it to `paper.md`. It performs no
conversion or metadata extraction.
"""

from __future__ import annotations

from pathlib import Path

from app.ingestion.exceptions import ExportError
from app.ingestion.models import ConvertedDocument
from app.utils.logger import get_logger

logger = get_logger()

MARKDOWN_FILENAME = "paper.md"


class MarkdownExporter:
    """Writes the markdown representation of a ConvertedDocument to disk."""

    def export(self, document: ConvertedDocument, output_dir: Path) -> Path:
        """Write the document's markdown content to `output_dir/paper.md`.

        Args:
            document: The converted document containing markdown content.
            output_dir: Directory the markdown file is written into.
                Created if it does not already exist.

        Returns:
            Path to the written markdown file.

        Raises:
            ExportError: If the markdown file cannot be written.
        """
        output_dir.mkdir(parents=True, exist_ok=True)
        target_path = output_dir / MARKDOWN_FILENAME

        try:
            with target_path.open("w", encoding="utf-8") as handle:
                handle.write(document.markdown)
        except OSError as exc:
            raise ExportError(f"Failed to write markdown to '{target_path}': {exc}") from exc

        logger.info("Exported markdown to {}", target_path)
        return target_path