from __future__ import annotations

class EmbeddingError(Exception):
    """"""

class EmptyChunkError(EmbeddingError):
    """"""
    def __init__(self, chunk_id: str | None = None) -> None:
        message = "Cannot generate embedding for an empty chunk"
        if chunk_id:
            message += f"chunk id: {chunk_id}"
        super().__init__(message)

class EmbeddingModelError(EmbeddingError):
    """"""
    def __init__(self,
                 model_name: str,
                 reason: str | None = None
                 ) -> None:
        message = f"embedding model {model_name} failed"
        if reason:
            message += f"reason: {reason}"
        super().__init__(message)


class EmbeddingConnectionError(EmbeddingError):
    """Raised when the embedding provider cannot be reached."""

    def __init__(
        self,
        endpoint: str,
        reason: str | None = None,
    ) -> None:
        message = f"Failed to connect to embedding provider at '{endpoint}'."
        if reason:
            message += f" Reason: {reason}"
        super().__init__(message)


class EmbeddingTimeoutError(EmbeddingError):
    """Raised when an embedding request exceeds the configured timeout."""

    def __init__(
        self,
        timeout: float,
    ) -> None:
        super().__init__(
            f"Embedding request timed out after {timeout:.2f} seconds."
        )


class EmbeddingDimensionError(EmbeddingError):
    """Raised when the embedding dimension does not match the expected size."""

    def __init__(
        self,
        expected: int,
        actual: int,
    ) -> None:
        super().__init__(
            f"Embedding dimension mismatch. Expected {expected}, received {actual}."
        )


class EmbeddingBatchError(EmbeddingError):
    """Raised when the embedding batch response is inconsistent."""

    def __init__(
        self,
        expected: int,
        actual: int,
    ) -> None:
        super().__init__(
            f"Embedding batch size mismatch. Expected {expected} embeddings, "
            f"received {actual}."
        )


class EmbeddingConfigError(EmbeddingError):
    """Raised when the embedding configuration is invalid."""

    def __init__(
        self,
        reason: str,
    ) -> None:
        super().__init__(f"Invalid embedding configuration: {reason}")