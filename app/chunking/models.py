"""Pydantic data models for structured document chunks."""

from __future__ import annotations

import hashlib
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ChunkMetadata(BaseModel):
    """Metadata associated with a single text chunk.

    Attributes:
        source_path: Path to the original document file.
        title: Extracted document title, if available.
        authors: Extracted list of author names.
        headers: Hierarchical path of document headings (e.g. ["Introduction", "Context"]).
        chunk_index: 0-indexed sequence number of the chunk within the document.
        token_count: The number of tokens in the chunk.
    """

    model_config = ConfigDict(frozen=True)

    source_path: str
    title: str | None = None
    authors: list[str] = Field(default_factory=list)
    headers: list[str] = Field(default_factory=list)
    chunk_index: int
    token_count: int


class Chunk(BaseModel):
    """A self-contained chunk of text with structural metadata.

    Attributes:
        id: Unique deterministic identifier (MD5 hash of the chunk text + source path + index).
        text: The text content of the chunk.
        metadata: The ChunkMetadata object containing structure and source details.
    """

    model_config = ConfigDict(frozen=True)

    id: str
    text: str
    metadata: ChunkMetadata

    @classmethod
    def create(cls, text: str, metadata: ChunkMetadata) -> Chunk:
        """Create a Chunk with a deterministically generated unique ID.

        Args:
            text: Text content of the chunk.
            metadata: ChunkMetadata metadata instance.

        Returns:
            A new Chunk instance with generated id.
        """
        # Create a stable unique ID based on the content and its position
        hasher = hashlib.md5()
        hasher.update(text.encode("utf-8"))
        hasher.update(metadata.source_path.encode("utf-8"))
        hasher.update(str(metadata.chunk_index).encode("utf-8"))
        chunk_id = hasher.hexdigest()

        return cls(id=chunk_id, text=text, metadata=metadata)
