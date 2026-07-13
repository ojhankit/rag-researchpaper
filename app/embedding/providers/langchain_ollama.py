"""LangChain-backed Ollama embedding provider.

Uses langchain-ollama's OllamaEmbeddings to generate dense vectors
via a locally running Ollama server. Includes sub-batch splitting,
configurable retries with exponential back-off, and dimension validation.
"""

from __future__ import annotations

import time

from langchain_ollama import OllamaEmbeddings

from app.config.settings import settings
from app.embedding.exceptions import (
    EmbeddingBatchError,
    EmbeddingConfigError,
    EmbeddingConnectionError,
    EmbeddingDimensionError,
    EmbeddingModelError,
    EmbeddingTimeoutError,
    EmptyChunkError,
)
from app.embedding.providers.base import BaseEmbedder
from app.utils.logger import get_logger

logger = get_logger()


class LangChainOllamaEmbedder(BaseEmbedder):
    """Embedding provider backed by a local Ollama instance via LangChain.

    Wraps OllamaEmbeddings from langchain-ollama. Splits large text lists
    into sub-batches, retries on transient failures with exponential back-off,
    and validates dimensionality of every returned vector.
    """

    def __init__(
        self,
        model: str | None = None,
        base_url: str | None = None,
        expected_dimensions: int | None = None,
        batch_size: int | None = None,
        timeout: float | None = None,
        retries: int | None = None,
    ) -> None:
        """Initialise the embedder from settings, with optional per-call overrides.

        Args:
            model: Ollama model name (default: settings.embedding.model).
            base_url: Ollama server base URL (default: settings.ollama.base_url).
            expected_dimensions: Expected vector length for validation
                (default: settings.embedding.dimensions).
            batch_size: Maximum texts per HTTP request
                (default: settings.embedding.batch_size).
            timeout: HTTP request timeout in seconds
                (default: settings.embedding.timeout).
            retries: Number of extra retry attempts after the first failure
                (default: settings.embedding.retries).
        """
        self._model = model if model is not None else settings.embedding.model
        self._base_url = (base_url if base_url is not None else settings.ollama.base_url).rstrip("/")
        self._expected_dimensions = (
            expected_dimensions if expected_dimensions is not None else settings.embedding.dimensions
        )
        self._batch_size = batch_size if batch_size is not None else settings.embedding.batch_size
        self._timeout = timeout if timeout is not None else settings.embedding.timeout
        self._retries = retries if retries is not None else settings.embedding.retries

        if not self._model:
            raise EmbeddingConfigError("Embedding model name cannot be empty.")
        if self._expected_dimensions <= 0:
            raise EmbeddingConfigError("Embedding dimensions must be a positive integer.")
        if self._batch_size <= 0:
            raise EmbeddingConfigError("Batch size must be a positive integer.")
        if self._timeout <= 0:
            raise EmbeddingConfigError("Timeout must be a positive number.")
        if self._retries < 0:
            raise EmbeddingConfigError("Retries cannot be negative.")

        self._client = OllamaEmbeddings(
            model=self._model,
            base_url=self._base_url,
        )

        logger.info(
            "Initialized LangChainOllamaEmbedder | model={} | endpoint={} | dimensions={}",
            self._model,
            self._base_url,
            self._expected_dimensions,
        )

    @property
    def model_name(self) -> str:
        """Return the Ollama model name."""
        return self._model

    @property
    def dimensions(self) -> int:
        """Return the expected vector dimensionality."""
        return self._expected_dimensions

    def embed(self, texts: list[str]) -> list[list[float]]:
        """Generate embeddings for a list of text strings.

        Splits input into sub-batches of `batch_size` and accumulates results.

        Args:
            texts: Non-empty list of strings to embed.

        Returns:
            A list of float vectors, one per input text, in input order.
        """
        if not texts:
            return []

        for text in texts:
            if not text.strip():
                raise EmptyChunkError()

        all_embeddings: list[list[float]] = []

        for batch_start in range(0, len(texts), self._batch_size):
            batch = texts[batch_start : batch_start + self._batch_size]
            batch_embeddings = self._embed_batch_with_retry(batch)
            all_embeddings.extend(batch_embeddings)

        return all_embeddings

    def _embed_batch_with_retry(self, texts: list[str]) -> list[list[float]]:
        """Embed one sub-batch with retry and exponential back-off.

        Args:
            texts: Sub-batch of strings (length <= batch_size).

        Returns:
            List of embedding vectors for this sub-batch.
        """
        start = time.perf_counter()

        for attempt in range(1, self._retries + 2):
            try:
                embeddings: list[list[float]] = self._client.embed_documents(texts)

                if len(embeddings) != len(texts):
                    raise EmbeddingBatchError(expected=len(texts), actual=len(embeddings))

                for vec in embeddings:
                    if len(vec) != self._expected_dimensions:
                        raise EmbeddingDimensionError(
                            expected=self._expected_dimensions, actual=len(vec)
                        )

                elapsed = time.perf_counter() - start
                logger.debug(
                    "Embedded sub-batch | size={} | time={:.2f}s | attempt={}",
                    len(texts),
                    elapsed,
                    attempt,
                )
                return embeddings

            except (EmbeddingBatchError, EmbeddingDimensionError, EmptyChunkError):
                # Logic errors — do not retry.
                raise

            except TimeoutError as exc:
                logger.warning(
                    "Embedding request timed out | attempt={}/{}",
                    attempt,
                    self._retries + 1,
                )
                if attempt > self._retries:
                    raise EmbeddingTimeoutError(timeout=self._timeout) from exc

            except ConnectionError as exc:
                logger.warning(
                    "Cannot connect to Ollama | endpoint={} | attempt={}/{}",
                    self._base_url,
                    attempt,
                    self._retries + 1,
                )
                if attempt > self._retries:
                    raise EmbeddingConnectionError(
                        endpoint=self._base_url, reason=str(exc)
                    ) from exc

            except Exception as exc:
                logger.warning(
                    "Embedding failed | attempt={}/{} | error={}",
                    attempt,
                    self._retries + 1,
                    exc,
                )
                if attempt > self._retries:
                    raise EmbeddingModelError(
                        model_name=self._model, reason=str(exc)
                    ) from exc

            wait = 2**attempt
            logger.debug("Retrying embedding in {}s (attempt {}/{})...", wait, attempt, self._retries + 1)
            time.sleep(wait)

        raise EmbeddingModelError(
            model_name=self._model,
            reason="Exhausted all retry attempts without a successful embedding response.",
        )