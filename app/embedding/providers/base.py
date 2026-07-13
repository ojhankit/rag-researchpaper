"""Base interface for all embedding providers."""

from __future__ import annotations

from abc import ABC, abstractmethod


class BaseEmbedder(ABC):
    """Abstract base class that every embedding provider must implement.

    Providers are responsible for connecting to a backend (Ollama, OpenAI, etc.)
    and returning one dense vector per input text string.
    """

    @abstractmethod
    def embed(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for a list of texts.

        Args:
            texts: Non-empty list of strings to embed.

        Returns:
            A list of float vectors, one per input text, in the same order.

        Raises:
            EmptyChunkError: If any text in the list is blank.
            EmbeddingConnectionError: If the provider cannot be reached.
            EmbeddingTimeoutError: If the request exceeds the timeout.
            EmbeddingBatchError: If the response count does not match the input count.
            EmbeddingDimensionError: If a returned vector has an unexpected length.
            EmbeddingModelError: For any other provider-side failure.
        """

    @property
    @abstractmethod
    def model_name(self) -> str:
        """Return the name of the underlying embedding model."""

    @property
    @abstractmethod
    def dimensions(self) -> int:
        """Return the expected dimensionality of the output vectors."""