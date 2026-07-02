"""
Custom exceptins hiearchy for the document ingestion pipeline

All exceptions raised by this package derive from DocumentError, which lets callers catch every ingestion related failure with single except clause, or catch a specific subtype when finegrained handling is req..
"""

from __future__ import annotations

class DocumentError(Exception):
    """Base class exception for all the document ingestion errors, never raised directly, always raise one of its subclasses
    """

class ValidationError(DocumentError):
    """Raised when a src doc fails preconvrsion validation,

    example includes missig file, empty file, unsupported extension
    """

class ConversionError(DocumentError):
    """Raised when a doc fails to convert into a structured representation
    
    Typically wraps an underlying error raised by the conversion engine
    """

class ExportError(DocumentError):
    """Raised when an exporter fails to write output artifacts to disk.
 
    Examples include filesystem permission errors, disk space issues, or
    attempts to overwrite an existing asset without explicit permission.
    """