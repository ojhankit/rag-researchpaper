"""Layout and artifact cleaning for extracted markdown."""

from __future__ import annotations

import re


class ArtifactCleaner:
    """Removes structural artifacts, layout noise, and consolidates whitespace."""

    def __init__(
        self,
        remove_images_placeholders: bool = True,
        strip_trailing_spaces: bool = True,
        collapse_consecutive_newlines: bool = True,
    ) -> None:
        """Initialize the cleaner with toggleable cleaning options.

        Args:
            remove_images_placeholders: If True, removes Docling's `<!-- image -->` comments.
            strip_trailing_spaces: If True, strips trailing whitespace from each line.
            collapse_consecutive_newlines: If True, collapses three or more consecutive
                newlines into exactly two newlines (one empty line).
        """
        self._remove_images_placeholders = remove_images_placeholders
        self._strip_trailing_spaces = strip_trailing_spaces
        self._collapse_consecutive_newlines = collapse_consecutive_newlines

    def clean(self, text: str) -> str:
        """Apply the enabled cleaning operations to the input markdown text.

        Args:
            text: Raw input markdown text.

        Returns:
            Cleaned markdown text.
        """
        if not text:
            return ""

        # 1. Remove Docling image placeholders if requested
        if self._remove_images_placeholders:
            # Matches "<!-- image -->" optionally surrounded by whitespace
            text = re.sub(r"\s*<!--\s*image\s*-->\s*", "\n\n", text)

        # 2. Strip trailing spaces from each line
        if self._strip_trailing_spaces:
            lines = [line.rstrip() for line in text.splitlines()]
            text = "\n".join(lines)

        # 3. Collapse consecutive newlines (more than 2 consecutive newlines)
        if self._collapse_consecutive_newlines:
            # Replace 3 or more newlines (possibly with spaces in between) with just 2 newlines
            text = re.sub(r"\n{3,}", "\n\n", text)

        # Ensure the document ends with exactly one newline if not empty
        text = text.strip()
        if text:
            text += "\n"

        return text
