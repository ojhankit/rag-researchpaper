"""Unit tests for the cleaning and normalization module."""

from __future__ import annotations

import pytest

from app.cleaning import ArtifactCleaner, MarkdownCleaner, UnicodeNormalizer


class TestUnicodeNormalizer:
    @pytest.fixture
    def normalizer(self) -> UnicodeNormalizer:
        return UnicodeNormalizer()

    def test_restores_ligatures(self, normalizer: UnicodeNormalizer) -> None:
        assert normalizer.normalize("ﬁle") == "file"
        assert normalizer.normalize("ﬂower") == "flower"
        assert normalizer.normalize("eﬀect") == "effect"
        assert normalizer.normalize("oﬃce") == "office"
        assert normalizer.normalize("baﬄe") == "baffle"
        assert normalizer.normalize("æon œconomy") == "aeon oeconomy"

    def test_normalizes_curly_quotes(self, normalizer: UnicodeNormalizer) -> None:
        assert normalizer.normalize("“hello”") == '"hello"'
        assert normalizer.normalize("‘single’") == "'single'"
        assert normalizer.normalize("it’s") == "it's"

    def test_normalizes_dashes_and_hyphens(self, normalizer: UnicodeNormalizer) -> None:
        assert normalizer.normalize("em—dash") == "em-dash"
        assert normalizer.normalize("en–dash") == "en-dash"
        assert normalizer.normalize("minus−sign") == "minus-sign"

    def test_normalizes_whitespace_characters(self, normalizer: UnicodeNormalizer) -> None:
        # \xa0 is non-breaking space, \u200b is zero-width space
        assert normalizer.normalize("hello\xa0world") == "hello world"
        assert normalizer.normalize("zero\u200bwidth") == "zerowidth"

    def test_applies_nfkc_unicode_normalization(self, normalizer: UnicodeNormalizer) -> None:
        # 2⁵ in compatibility form
        assert normalizer.normalize("2⁵") == "25"


class TestArtifactCleaner:
    @pytest.fixture
    def cleaner(self) -> ArtifactCleaner:
        return ArtifactCleaner()

    def test_removes_image_placeholders(self, cleaner: ArtifactCleaner) -> None:
        text = "Hello world.\n\n<!-- image -->\n\nSome more text."
        expected = "Hello world.\n\nSome more text.\n"
        assert cleaner.clean(text) == expected

    def test_strips_trailing_whitespace(self, cleaner: ArtifactCleaner) -> None:
        text = "line with spaces   \nanother line\t\n"
        expected = "line with spaces\nanother line\n"
        assert cleaner.clean(text) == expected

    def test_collapses_consecutive_newlines(self, cleaner: ArtifactCleaner) -> None:
        text = "paragraph 1\n\n\n\n\nparagraph 2"
        expected = "paragraph 1\n\nparagraph 2\n"
        assert cleaner.clean(text) == expected

    def test_handles_empty_or_whitespace_input(self, cleaner: ArtifactCleaner) -> None:
        assert cleaner.clean("") == ""
        assert cleaner.clean("   \n\n   ") == ""


class TestMarkdownCleaner:
    def test_integrates_cleaning_and_normalization(self) -> None:
        cleaner = MarkdownCleaner()
        raw_text = "  “ﬁrst” line   \n\n\n<!-- image -->\n\nsecond—line\xa0here\n"
        expected = '"first" line\n\nsecond-line here\n'
        assert cleaner.clean(raw_text) == expected
