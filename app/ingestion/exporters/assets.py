"""Exporter responsible for writing extracted figures and tables to disk.

Figures are written as PNG files and tables as markdown files, each under
their own subdirectory of the document's output directory. Existing files
are never overwritten unless explicitly requested.
"""

from __future__ import annotations

from pathlib import Path

from app.ingestion.exceptions import ExportError
from app.ingestion.models import ConvertedDocument
from app.utils.logger import get_logger

logger = get_logger()

FIGURES_DIRNAME = "figures"
TABLES_DIRNAME = "tables"


class AssetsExporter:
    """Writes extracted figures and tables from a ConvertedDocument to disk."""

    def export(
        self,
        document: ConvertedDocument,
        output_dir: Path,
        overwrite: bool = False,
    ) -> tuple[list[Path], list[Path]]:
        """Write all figures and tables belonging to a document.

        Args:
            document: The converted document containing figures and tables.
            output_dir: Base output directory for this document. Figures
                and tables are written to `output_dir/figures` and
                `output_dir/tables` respectively.
            overwrite: Whether existing asset files may be overwritten.

        Returns:
            A tuple of (figure_paths, table_paths) written to disk.

        Raises:
            ExportError: If an asset file already exists and overwrite is
                False, or if a write operation fails.
        """
        figures_dir = output_dir / FIGURES_DIRNAME
        tables_dir = output_dir / TABLES_DIRNAME

        figure_paths = [
            self._write_bytes(figures_dir, f"{figure.identifier}.png", figure.image_bytes, overwrite)
            for figure in document.figures
            if figure.image_bytes
        ]
        table_paths = [
            self._write_text(tables_dir, f"{table.identifier}.md", table.data, overwrite)
            for table in document.tables
        ]

        logger.info(
            "Exported {} figure(s) and {} table(s) for '{}'",
            len(figure_paths),
            len(table_paths),
            document.source_path.name,
        )
        return figure_paths, table_paths

    @staticmethod
    def _write_bytes(directory: Path, filename: str, data: bytes, overwrite: bool) -> Path:
        """Write raw bytes to `directory/filename`, creating directories as needed.

        Args:
            directory: Target directory for the file.
            filename: Name of the file to write.
            data: Raw bytes to write.
            overwrite: Whether an existing file at the target path may be
                overwritten.

        Returns:
            Path to the written file.

        Raises:
            ExportError: If the file already exists and overwrite is False,
                or if the write fails.
        """
        directory.mkdir(parents=True, exist_ok=True)
        target_path = directory / filename
        if target_path.exists() and not overwrite:
            raise ExportError(f"Refusing to overwrite existing asset: {target_path}")

        try:
            with target_path.open("wb") as handle:
                handle.write(data)
        except OSError as exc:
            raise ExportError(f"Failed to write asset to '{target_path}': {exc}") from exc
        return target_path

    @staticmethod
    def _write_text(directory: Path, filename: str, data: str, overwrite: bool) -> Path:
        """Write text content to `directory/filename`, creating directories as needed.

        Args:
            directory: Target directory for the file.
            filename: Name of the file to write.
            data: Text content to write.
            overwrite: Whether an existing file at the target path may be
                overwritten.

        Returns:
            Path to the written file.

        Raises:
            ExportError: If the file already exists and overwrite is False,
                or if the write fails.
        """
        directory.mkdir(parents=True, exist_ok=True)
        target_path = directory / filename
        if target_path.exists() and not overwrite:
            raise ExportError(f"Refusing to overwrite existing asset: {target_path}")

        try:
            with target_path.open("w", encoding="utf-8") as handle:
                handle.write(data)
        except OSError as exc:
            raise ExportError(f"Failed to write asset to '{target_path}': {exc}") from exc
        return target_path