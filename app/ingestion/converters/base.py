"""Abstract interface for document conversion engines.
 
Any class that implements DocumentConverter can be injected into
IngestionPipeline, so swapping Docling for a different conversion engine
later requires only a new implementation of this interface — no changes
to the pipeline or exporters.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from app.ingestion.models import ConvertedDocument

class DocumentConverter(ABC):
    """Interface for components that turn a source file into a ConvertedDocument.

    """
    
    @abstractmethod
    def validate(self, source_path: Path) -> None:
        """Validate that a source file can be processed.
 
        Args:
            source_path: Path to the candidate source file.
 
        Raises:
            ValidationError: If the file is missing, unreadable, empty, or
                has an unsupported extension.
        """
 
    @abstractmethod
    def convert(self, source_path: Path) -> ConvertedDocument:
        """Convert a previously validated source file into a ConvertedDocument.
 
        Args:
            source_path: Path to a source file that has already passed
                validate().
 
        Returns:
            A ConvertedDocument containing markdown, metadata, figures, and
            tables extracted from the source file.
 
        Raises:
            ConversionError: If the underlying conversion engine fails.
        """