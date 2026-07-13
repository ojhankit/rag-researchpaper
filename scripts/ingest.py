"""Typer CLI entry point for running the document ingestion pipeline.

Usage:
    python scripts/ingest.py --file path/to/paper.pdf
    python scripts/ingest.py --input-directory path/to/papers/
"""

from __future__ import annotations

from pathlib import Path

import typer

from app.chunking import HeaderAwareChunker
from app.cleaning import MarkdownCleaner
from app.ingestion.converters.docling_converter import DoclingConverter
from app.ingestion.exceptions import DocumentError
from app.ingestion.exporters.assets import AssetsExporter
from app.ingestion.exporters.markdown import MarkdownExporter
from app.ingestion.exporters.metadata import MetadataExporter
from app.ingestion.pipeline import IngestionPipeline
from app.utils.logger import get_logger

logger = get_logger()

app = typer.Typer(help="Ingest research paper PDFs into structured markdown, metadata, assets, and chunks.")

_PDF_GLOB = "*.pdf"
_DEFAULT_OUTPUT_DIR = Path("output")


def _build_pipeline(chunk_size: int, chunk_overlap: int) -> IngestionPipeline:
    """Construct an IngestionPipeline wired with production components.

    Args:
        chunk_size: Maximum token size per chunk.
        chunk_overlap: Token overlap between consecutive chunks.

    Returns:
        A ready-to-use IngestionPipeline instance.
    """
    return IngestionPipeline(
        converter=DoclingConverter(),
        markdown_exporter=MarkdownExporter(),
        metadata_exporter=MetadataExporter(),
        assets_exporter=AssetsExporter(),
        markdown_cleaner=MarkdownCleaner(),
        chunker=HeaderAwareChunker(chunk_size=chunk_size, chunk_overlap=chunk_overlap),
    )


def _resolve_targets(file: Path | None, input_directory: Path | None) -> list[Path]:
    """Resolve the list of PDF files to ingest from mutually exclusive CLI options.

    Args:
        file: Optional single PDF file path.
        input_directory: Optional directory to scan for PDF files.

    Returns:
        A list of PDF file paths to process.

    Raises:
        typer.BadParameter: If neither or both options are provided, or if
            no PDF files are found in the given directory.
    """
    if file is None and input_directory is None:
        raise typer.BadParameter("Provide either --file or --input-directory.")
    if file is not None and input_directory is not None:
        raise typer.BadParameter("Provide only one of --file or --input-directory.")
    if file is not None:
        return [file]

    targets = sorted(input_directory.glob(_PDF_GLOB))  # type: ignore[union-attr]
    if not targets:
        raise typer.BadParameter(f"No PDF files found in '{input_directory}'.")
    return targets


@app.command()
def ingest(
    file: Path | None = typer.Option(None, "--file", help="Path to a single PDF file to ingest."),
    input_directory: Path | None = typer.Option(
        None, "--input-directory", help="Directory containing PDF files to ingest."
    ),
    output_dir: Path = typer.Option(
        _DEFAULT_OUTPUT_DIR, "--output-dir", help="Root directory for ingestion outputs."
    ),
    overwrite_assets: bool = typer.Option(
        False, "--overwrite-assets", help="Allow overwriting existing figure/table files."
    ),
    chunk_size: int = typer.Option(
        512, "--chunk-size", help="Maximum token size per chunk."
    ),
    chunk_overlap: int = typer.Option(
        64, "--chunk-overlap", help="Token overlap between consecutive chunks."
    ),
) -> None:
    """Ingest one PDF file or every PDF file in a directory, clean output, and generate chunks."""
    targets = _resolve_targets(file, input_directory)
    pipeline = _build_pipeline(chunk_size=chunk_size, chunk_overlap=chunk_overlap)

    failures = 0
    for target in targets:
        try:
            pipeline.run(target, output_dir, overwrite_assets=overwrite_assets)
        except DocumentError as exc:
            failures += 1
            logger.error("Ingestion failed for '{}': {}", target, exc)

    if failures:
        logger.warning("{}/{} document(s) failed to ingest.", failures, len(targets))
        raise typer.Exit(code=1)

    logger.success("Successfully ingested {} document(s).", len(targets))


if __name__ == "__main__":
    app()