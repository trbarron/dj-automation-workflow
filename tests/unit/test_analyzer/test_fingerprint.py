"""Tests for audio fingerprinting."""

import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest


class TestFingerprinter:
    """Tests for Fingerprinter class."""

    def test_generate_fingerprint_returns_string(self):
        """Test that fingerprint generation returns a string."""
        # Mock acoustid at sys.modules level before importing
        mock_acoustid = MagicMock()
        mock_acoustid.fingerprint_file.return_value = (180.0, "AQAA...")

        with patch.dict(sys.modules, {"acoustid": mock_acoustid}):
            # Force reimport with mock
            import importlib
            import src.analyzer.fingerprint as fp_module

            # Manually set acoustid available
            original_available = fp_module.ACOUSTID_AVAILABLE
            fp_module.ACOUSTID_AVAILABLE = True
            fp_module.acoustid = mock_acoustid

            try:
                fingerprinter = fp_module.Fingerprinter()
                result = fingerprinter.generate_fingerprint("/path/to/audio.mp3")

                assert result is not None
                assert isinstance(result, str)
                mock_acoustid.fingerprint_file.assert_called_once()
            finally:
                fp_module.ACOUSTID_AVAILABLE = original_available

    def test_generate_fingerprint_file_not_found(self):
        """Test fingerprint generation with missing file."""
        # Mock acoustid at sys.modules level
        mock_acoustid = MagicMock()
        mock_acoustid.fingerprint_file.side_effect = Exception("File not found")

        with patch.dict(sys.modules, {"acoustid": mock_acoustid}):
            import src.analyzer.fingerprint as fp_module

            original_available = fp_module.ACOUSTID_AVAILABLE
            fp_module.ACOUSTID_AVAILABLE = True
            fp_module.acoustid = mock_acoustid

            try:
                fingerprinter = fp_module.Fingerprinter()
                result = fingerprinter.generate_fingerprint("/nonexistent/file.mp3")

                assert result is None
            finally:
                fp_module.ACOUSTID_AVAILABLE = original_available

    def test_compare_identical_fingerprints(self):
        """Test comparing identical fingerprints returns high similarity."""
        from src.analyzer.fingerprint import Fingerprinter

        fingerprinter = Fingerprinter()

        fp1 = "AQAABCDEF"
        fp2 = "AQAABCDEF"

        similarity = fingerprinter.compare_fingerprints(fp1, fp2)

        assert similarity == 1.0

    def test_compare_different_fingerprints(self):
        """Test comparing different fingerprints returns low similarity."""
        from src.analyzer.fingerprint import Fingerprinter

        fingerprinter = Fingerprinter()

        fp1 = "AQAABCDEF"
        fp2 = "XYZZZZZZZ"

        similarity = fingerprinter.compare_fingerprints(fp1, fp2)

        assert similarity < 1.0

    def test_is_duplicate_threshold(self):
        """Test duplicate detection with threshold."""
        from src.analyzer.fingerprint import Fingerprinter

        fingerprinter = Fingerprinter()

        # Same fingerprint should be duplicate
        assert fingerprinter.is_duplicate("AQAA", "AQAA", threshold=0.8) is True

        # Completely different should not be duplicate
        # Note: Simple string comparison, real fingerprints use more sophisticated matching
        assert fingerprinter.is_duplicate("AAAA", "ZZZZ", threshold=0.8) is False
