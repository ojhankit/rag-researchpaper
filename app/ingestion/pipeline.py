"""Orchestration of the document ingestion pipeline.

IngestionPipeline contains no business logic of its own. It coordinates a
DocumentConverter and a set of exporters — each supplied via dependency
injection — in a fixed sequence: validate, convert, export markdown,
export metadata, export assets, log success.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from app.ingestion.converters.base import DocumentConverter
from app.ingestion.exporters.assets import AssetsExporter
from app.ingestion.exporters.markdown import MarkdownExporter
from app.ingestion.exporters.metadata import MetadataExporter
from app.utils.logger import get_logger

logger = get_logger()


@dataclass(slots=True)
class IngestionResult:
    """Summary of a completed ingestion run for a single document.

    Attributes:
        source_path: Path to the original source file.
        output_dir: Directory the document's outputs were written to.
        markdown_path: Path to the exported markdown file.
        metadata_path: Path to the exported metadata file.
        figure_paths: Paths to exported figure files.
        table_paths: Paths to exported table files.
    """

    source_path: Path
    output_dir: Path
    markdown_path: Path
    metadata_path: Path
    figure_paths: list[Path]
    table_paths: list[Path]


class IngestionPipeline:
    """Orchestrates validation, conversion, and export for a single document.

    Every collaborator is injected at construction time so components can
    be swapped or mocked independently of one another.
    """

    def __init__(
        self,
        converter: DocumentConverter,
        markdown_exporter: MarkdownExporter,
        metadata_exporter: MetadataExporter,
        assets_exporter: AssetsExporter,
    ) -> None:
        """Initialize the pipeline with its collaborating components.

        Args:
            converter: Component that validates and converts source files.
            markdown_exporter: Component that writes markdown output.
            metadata_exporter: Component that writes metadata output.
            assets_exporter: Component that writes figure and table output.
        """
        self._converter = converter
        self._markdown_exporter = markdown_exporter
        self._metadata_exporter = metadata_exporter
        self._assets_exporter = assets_exporter

    def run(
        self,
        source_path: Path,
        output_root: Path,
        overwrite_assets: bool = False,
    ) -> IngestionResult:
        """Run the full ingestion pipeline for a single source document.

        Args:
            source_path: Path to the source PDF file.
            output_root: Root directory under which a per-document output
                directory (named after the source file stem) is created.
            overwrite_assets: Whether existing figure/table files may be
                overwritten.

        Returns:
            An IngestionResult summarizing every written output path.

        Raises:
            ValidationError: If the source document fails validation.
            ConversionError: If conversion fails.
            ExportError: If any export step fails.
        """
        logger.info("Starting ingestion for '{}'", source_path)

        self._converter.validate(source_path)
        document = self._converter.convert(source_path)

        output_dir = output_root / source_path.stem
        markdown_path = self._markdown_exporter.export(document, output_dir)
        metadata_path = self._metadata_exporter.export(document, output_dir)
        figure_paths, table_paths = self._assets_exporter.export(
            document, output_dir, overwrite=overwrite_assets
        )

        logger.success("Completed ingestion for '{}' -> '{}'", source_path.name, output_dir)

        return IngestionResult(
            source_path=source_path,
            output_dir=output_dir,
            markdown_path=markdown_path,
            metadata_path=metadata_path,
            figure_paths=figure_paths,
            table_paths=table_paths,
        )