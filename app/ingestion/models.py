"""Domain models used across the ingestion pipeline

ConvertedDocument, Figure, and Table are lightweight internal carriers
produced by a DocumentConverter and consumed by exporters; they use
dataclasses(slots=True) since no external validation is required.

DocumentMetadata is a Pydantic model because it is the artifact ultimately
serialized to disk as metadata.json and benefits from schema validation.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

@dataclass(slots=True)
class Figure:
    """An img extracted from the document.

    Attribute:
        identifier: Stable identifier used to name the exported file
        image_bytes:  Raw encoded image bytes (PNG). Empty if extraction of the image data failed.
        caption: Optional caption text associated with the figure.
        page_number: Optional 1-indexed page the figure appears on.
    """

    identifier: str
    image_bytes: bytes
    caption: str | None = None
    page_number: int | None = None

@dataclass(slots=True)
class Table:
    """A table extracted from a source document.
 
    Attributes:
        identifier: Stable identifier used to name the exported file
            (e.g. "table-1").
        data: Markdown (or plain-text fallback) representation of the
            table content.
        caption: Optional caption text associated with the table.
        page_number: Optional 1-indexed page the table appears on.
    """
 
    identifier: str
    data: str
    caption: str | None = None
    page_number: int | None = None
 
@dataclass(slots=True)
class ConvertedDocument:
    """In-memory representation of a document produced by a DocumentConverter.
 
    This object is the single hand-off point between conversion and
    export: converters populate it, exporters read from it, and no file
    I/O happens while it is being built.
 
    Attributes:
        source_path: Path to the original source file.
        markdown: Full markdown export of the document body.
        title: Best-effort extracted document title.
        authors: Best-effort extracted list of author names.
        page_count: Number of pages in the source document.
        figures: Figures extracted from the document.
        tables: Tables extracted from the document.
        raw_metadata: Additional engine-specific metadata, kept as a
            JSON-serializable dict for forward compatibility.
    """
 
    source_path: Path
    markdown: str
    title: str | None
    authors: list[str] = field(default_factory=list)
    page_count: int = 0
    figures: list[Figure] = field(default_factory=list)
    tables: list[Table] = field(default_factory=list)
    raw_metadata: dict[str, Any] = field(default_factory=dict)
 

class DocumentMetadata(BaseModel):
    """Validated metadata written to metadata.json for a single document.
 
    Attributes:
        filename: Name of the original source file.
        title: Extracted document title, if available.
        authors: Extracted list of author names.
        page_count: Number of pages in the source document.
        num_figures: Number of figures extracted from the document.
        num_tables: Number of tables extracted from the document.
        processed_at: UTC timestamp when ingestion completed.
        source_path: Absolute or relative path to the original source file.
    """
 
    model_config = ConfigDict(frozen=True)
 
    filename: str
    title: str | None = None
    authors: list[str] = Field(default_factory=list)
    page_count: int = 0
    num_figures: int = 0
    num_tables: int = 0
    processed_at: datetime
    source_path: str