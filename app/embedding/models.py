"""Pydantic data models for the embedding phase.

EmbeddedChunk ties a Chunk to its dense vector representation.
EmbeddingBatch is a list of EmbeddedChunks produced from a single document.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from app.chunking.models import Chunk


class EmbeddedChunk(BaseModel):
    """A chunk paired with its dense vector embedding.

    Attributes:
        chunk: The original Chunk, including text and hierarchical metadata.
        embedding: Dense vector produced by the embedding model.
        model_name: Name of the model that produced the embedding.
        dimensions: Length of the embedding vector.
    """

    model_config = ConfigDict(frozen=True)

    chunk: Chunk
    embedding: list[float]
    model_name: str
    dimensions: int = Field(ge=1)

    @classmethod
    def create(cls, chunk: Chunk, embedding: list[float], model_name: str) -> EmbeddedChunk:
        """Create an EmbeddedChunk, deriving dimensions automatically.

        Args:
            chunk: The source Chunk.
            embedding: Dense float vector.
            model_name: Model name that produced the vector.

        Returns:
            A fully populated EmbeddedChunk.
        """
        return cls(
            chunk=chunk,
            embedding=embedding,
            model_name=model_name,
            dimensions=len(embedding),
        )


class EmbeddingBatch(BaseModel):
    """A batch of embedded chunks produced from a single document.

    Attributes:
        items: List of EmbeddedChunks.
        model_name: Embedding model used for this batch.
    """

    model_config = ConfigDict(frozen=True)

    items: list[EmbeddedChunk]
    model_name: str

    @property
    def count(self) -> int:
        """Return the number of embedded chunks in this batch."""
        return len(self.items)