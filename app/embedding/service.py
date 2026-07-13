"""Embedding service: converts a list of Chunks into EmbeddedChunks.

EmbeddingService is a thin coordinator that:
1. Extracts text from each Chunk.
2. Delegates to a BaseEmbedder for vector generation.
3. Wraps each (chunk, vector) pair into an EmbeddedChunk.
4. Returns an EmbeddingBatch.
"""

from __future__ import annotations

from app.chunking.models import Chunk
from app.embedding.exceptions import EmbeddingError
from app.embedding.models import EmbeddedChunk, EmbeddingBatch
from app.embedding.providers.base import BaseEmbedder
from app.utils.logger import get_logger

logger = get_logger()


class EmbeddingService:
    """Coordinates embedding generation for a list of chunks.

    Injects a BaseEmbedder at construction time so the provider
    can be swapped or mocked in tests.
    """

    def __init__(self, embedder: BaseEmbedder) -> None:
        """Initialize the service with an embedding provider.

        Args:
            embedder: Any implementation of BaseEmbedder.
        """
        self._embedder = embedder

    def embed_chunks(self, chunks: list[Chunk]) -> EmbeddingBatch:
        """Generate embeddings for all chunks and return an EmbeddingBatch.

        Args:
            chunks: List of Chunk objects to embed.

        Returns:
            EmbeddingBatch containing one EmbeddedChunk per input chunk,
            in the same order.

        Raises:
            EmbeddingError: On any provider-level failure.
        """
        if not chunks:
            logger.debug("embed_chunks called with an empty list; returning empty batch.")
            return EmbeddingBatch(items=[], model_name=self._embedder.model_name)

        texts = [chunk.text for chunk in chunks]

        logger.info(
            "Embedding {} chunk(s) with model '{}'",
            len(chunks),
            self._embedder.model_name,
        )

        vectors = self._embedder.embed(texts)

        if len(vectors) != len(chunks):
            raise EmbeddingError(
                f"Embedder returned {len(vectors)} vectors for {len(chunks)} chunks."
            )

        items = [
            EmbeddedChunk.create(chunk=chunk, embedding=vec, model_name=self._embedder.model_name)
            for chunk, vec in zip(chunks, vectors)
        ]

        logger.info(
            "Embedding complete | chunks={} | model={} | dimensions={}",
            len(items),
            self._embedder.model_name,
            self._embedder.dimensions,
        )

        return EmbeddingBatch(items=items, model_name=self._embedder.model_name)
