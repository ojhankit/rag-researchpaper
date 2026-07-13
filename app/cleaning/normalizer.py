"""Unicode and character-level normalization for extracted text."""

from __future__ import annotations

import unicodedata

# Common ligatures mapped to their standard individual character equivalents
_LIGATURE_MAP = {
    "ﬁ": "fi",
    "ﬂ": "fl",
    "ﬀ": "ff",
    "ﬃ": "ffi",
    "ﬄ": "ffl",
    "ﬆ": "st",
    "œ": "oe",
    "æ": "ae",
    "Œ": "OE",
    "Æ": "AE",
}

# Curly quotes and apostrophes mapped to standard ASCII quotes
_QUOTE_MAP = {
    "“": '"',
    "”": '"',
    "„": '"',
    "‘": "'",
    "’": "'",
    "‚": "'",
    "′": "'",
    "″": '"',
}

# Various dashes and hyphens mapped to a standard hyphen-minus
_DASH_MAP = {
    "—": "-",  # em dash
    "–": "-",  # en dash
    "‐": "-",  # hyphen
    "−": "-",  # mathematical minus
    "‒": "-",  # figure dash
    "―": "-",  # horizontal bar
}

# Non-standard spaces mapped to regular ASCII space
_SPACE_MAP = {
    "\xa0": " ",  # non-breaking space
    "\u2000": " ",
    "\u2001": " ",
    "\u2002": " ",
    "\u2003": " ",
    "\u2004": " ",
    "\u2005": " ",
    "\u2006": " ",
    "\u2007": " ",
    "\u2008": " ",
    "\u2009": " ",
    "\u200a": " ",
    "\u202f": " ",
    "\u205f": " ",
    "\u3000": " ",
    "\u200b": "",   # zero-width space (removed)
}


class UnicodeNormalizer:
    """Standardizes Unicode representations, replaces ligatures, and normalizes characters."""

    def __init__(
        self,
        normalize_unicode: bool = True,
        restore_ligatures: bool = True,
        normalize_quotes: bool = True,
        normalize_dashes: bool = True,
        normalize_spaces: bool = True,
    ) -> None:
        """Initialize the normalizer with toggleable normalization options.

        Args:
            normalize_unicode: If True, applies standard NFKC Unicode normalization.
            restore_ligatures: If True, maps common ligatures to standard characters.
            normalize_quotes: If True, standardizes curly quotes/apostrophes.
            normalize_dashes: If True, standardizes dashes and hyphens.
            normalize_spaces: If True, standardizes non-standard whitespace characters.
        """
        self._normalize_unicode = normalize_unicode
        self._restore_ligatures = restore_ligatures
        self._normalize_quotes = normalize_quotes
        self._normalize_dashes = normalize_dashes
        self._normalize_spaces = normalize_spaces

    def normalize(self, text: str) -> str:
        """Apply the enabled normalizations to the input text.

        Args:
            text: Raw input markdown or text.

        Returns:
            Normalized text.
        """
        if not text:
            return ""

        # 1. Unicode Normalization Form KC (Compatibility Decomposition, Canonical Composition)
        # This converts characters like compat characters to their canonical standard form.
        if self._normalize_unicode:
            text = unicodedata.normalize("NFKC", text)

        # 2. Restore Ligatures
        if self._restore_ligatures:
            for ligature, replacement in _LIGATURE_MAP.items():
                text = text.replace(ligature, replacement)

        # 3. Normalize Quotes and Apostrophes
        if self._normalize_quotes:
            for curly, straight in _QUOTE_MAP.items():
                text = text.replace(curly, straight)

        # 4. Normalize Hyphens and Dashes
        if self._normalize_dashes:
            for dash, replacement in _DASH_MAP.items():
                text = text.replace(dash, replacement)

        # 5. Normalize spaces
        if self._normalize_spaces:
            for space_char, replacement in _SPACE_MAP.items():
                text = text.replace(space_char, replacement)

        return text
