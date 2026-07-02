"""Docling backed implmn of DocumentConverter

"""

from __future__ import annotations
import io
from pathlib import Path
from typing import Any

from docling.datamodel.base_models import InputFormat
from docling.datamodel.pipeline_options import PdfPipelineOptions
from docling.document_converter import (
    DocumentConverter as DoclingConverterEngine,
    PdfFormatOption,
)
from app.ingestion.converters.base import DocumentConverter
from app.ingestion.exceptions import ConversionError, ValidationError
from app.ingestion.models import ConvertedDocument, Figure, Table
from app.utils.logger import get_logger

logger = get_logger()
 
_SUPPORTED_EXTENSIONS = frozenset({".pdf"})
_MIN_FILE_SIZE_BYTES = 1

class DoclingConverter(DocumentConverter):
    """Converts PDF documents into a ConvertedDocument using Docling.
 
    The Docling engine itself is injected so tests can supply a mock and
    avoid downloading or running real conversion models.
    """

    def __init__(self, engine: DoclingConverterEngine | None = None) -> None:
        if engine is not None:
            self._engine = engine
            return

        pipeline_options = PdfPipelineOptions()
        pipeline_options.do_ocr = False

        self._engine = DoclingConverterEngine(
            format_options={
                InputFormat.PDF: PdfFormatOption(
                    pipeline_options=pipeline_options,
                )
            }
        )
    
    def validate(self, source_path: Path) -> None:

        if not source_path.exists():
            raise ValidationError(f"Source file does not exist: {source_path}")
        if not source_path.is_file():
            raise ValidationError(f"Source file is not a file {source_path}")
        if source_path.suffix.lower() not in _SUPPORTED_EXTENSIONS:
            raise ValidationError(
                f"Unsupported file extension '{source_path.suffix}'. "
                f"Expected one of: {sorted(_SUPPORTED_EXTENSIONS)}"
            )
        if source_path.stat().st_size < _MIN_FILE_SIZE_BYTES:
            raise ValidationError(f"Source file is empty: {source_path}")
        
        logger.debug("Validated source file: {}", source_path)
    
    def convert(self, source_path: Path) -> ConvertedDocument:

        document = self._run_engine(source_path)

        converted = ConvertedDocument(
            source_path=source_path,
            markdown=document.export_to_markdown(),
            title=self._extract_title(document),
            authors=self._extract_authors(document),
            page_count=self._extract_page_count(document),
            figures=self._extract_figures(document),
            tables=self._extract_tables(document),
            raw_metadata=self._extract_raw_metadata(document),
        )
 
        logger.info(
            "Converted '{}': {} page(s), {} figure(s), {} table(s)",
            source_path.name,
            converted.page_count,
            len(converted.figures),
            len(converted.tables),
        )
        return converted

    def _run_engine(self, source_path: Path) -> Any:
        try:
            result = self._engine.convert(str(source_path))
            return result.document
        except Exception as exc:  # noqa: BLE001 - external library boundary
            raise ConversionError(f"Docling failed to convert '{source_path}': {exc}") from exc
    
    @staticmethod
    def _extract_title(document: Any) -> str | None:
        """Best-effort extraction of a document title from Docling metadata.
 
        Args:
            document: The Docling document object.
 
        Returns:
            The extracted title, or None if unavailable.
        """
        origin = getattr(document, "origin", None)
        title = getattr(origin, "filename", None) if origin is not None else None
        return title or getattr(document, "name", None)
 
    @staticmethod
    def _extract_authors(document: Any) -> list[str]:
        """Best-effort extraction of author names from Docling metadata.
 
        Args:
            document: The Docling document object.
 
        Returns:
            A list of author names, empty if unavailable.
        """
        meta = getattr(document, "document_metadata", None) or getattr(document, "meta", None)
        authors = getattr(meta, "authors", None) if meta is not None else None
        return list(authors) if authors else []
 
    @staticmethod
    def _extract_page_count(document: Any) -> int:
        """Best-effort extraction of the page count from Docling metadata.
 
        Args:
            document: The Docling document object.
 
        Returns:
            The number of pages, or 0 if unavailable.
        """
        pages = getattr(document, "pages", None)
        return len(pages) if pages else 0
 
    @staticmethod
    def _extract_figures(document: Any) -> list[Figure]:
        """Extract picture elements from a Docling document as PNG-encoded Figures.
 
        Args:
            document: The Docling document object.
 
        Returns:
            A list of Figure instances. Figures whose image data could not
            be encoded are still included, with empty image bytes.
        """
        figures: list[Figure] = []
        for index, picture in enumerate(getattr(document, "pictures", None) or []):
            figures.append(
                Figure(
                    identifier=f"figure-{index + 1}",
                    image_bytes=DoclingConverter._encode_picture(picture, index),
                    caption=getattr(picture, "caption_text", None),
                )
            )
        return figures
 
    @staticmethod
    def _encode_picture(picture: Any, index: int) -> bytes:
        """Encode a Docling picture element's image data as PNG bytes.
 
        Args:
            picture: A single Docling picture element.
            index: Position of the picture, used only for log messages.
 
        Returns:
            PNG-encoded bytes, or an empty bytes object if encoding fails.
        """
        image = getattr(picture, "image", None)
        pil_image = getattr(image, "pil_image", None) if image is not None else None
        if pil_image is None:
            return b""
 
        try:
            buffer = io.BytesIO()
            pil_image.save(buffer, format="PNG")
            return buffer.getvalue()
        except (OSError, ValueError) as exc:
            logger.warning("Could not encode figure {}: {}", index, exc)
            return b""
 
    @staticmethod
    def _extract_tables(document: Any) -> list[Table]:
        """Extract table elements from a Docling document as markdown-backed Tables.
 
        Args:
            document: The Docling document object.
 
        Returns:
            A list of Table instances.
        """
        tables: list[Table] = []
        for index, table in enumerate(getattr(document, "tables", None) or []):
            export = getattr(table, "export_to_markdown", None)
            data = export() if callable(export) else str(table)
            tables.append(
                Table(
                    identifier=f"table-{index + 1}",
                    data=data,
                    caption=getattr(table, "caption_text", None),
                )
            )
        return tables
 
    @staticmethod
    def _extract_raw_metadata(document: Any) -> dict[str, Any]:
        """Capture a small, JSON-serializable snapshot of extra Docling metadata.
 
        Args:
            document: The Docling document object.
 
        Returns:
            A dict of supplementary metadata. Empty if unavailable.
        """
        texts = getattr(document, "texts", None)
        return {"num_text_elements": len(texts)} if texts is not None else {}