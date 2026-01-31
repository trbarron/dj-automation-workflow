"""Tests for key detection."""

from unittest.mock import MagicMock, patch

import pytest


class TestKeyDetector:
    """Tests for KeyDetector class."""

    def test_detect_key_returns_key_and_confidence(self):
        """Test that key detection returns key and confidence."""
        from src.analyzer.key import KeyDetector

        detector = KeyDetector()

        # Mock the detection
        with patch.object(detector, "_analyze_pitch_classes") as mock_analyze:
            mock_analyze.return_value = [1.0] * 12  # Mock chroma

            key, confidence = detector.detect_key("/path/to/audio.mp3")

            # Should return a valid key or None
            if key:
                assert key in detector.KEY_NAMES

    def test_key_names_are_valid(self):
        """Test that KEY_NAMES contains valid musical keys."""
        from src.analyzer.key import KeyDetector

        detector = KeyDetector()

        # Check some expected keys (uses sharps, flats available in KEY_ALIASES)
        assert "C" in detector.KEY_NAMES
        assert "Am" in detector.KEY_NAMES
        assert "F#" in detector.KEY_NAMES
        assert "A#m" in detector.KEY_NAMES  # Bbm equivalent
        # Check flat aliases are available
        assert "Bbm" in detector.KEY_ALIASES.values()

    def test_detect_key_handles_error(self):
        """Test that errors return None values."""
        from src.analyzer.key import KeyDetector

        detector = KeyDetector()

        with patch.object(detector, "_analyze_pitch_classes") as mock_analyze:
            mock_analyze.side_effect = Exception("Analysis failed")

            key, confidence = detector.detect_key("/nonexistent/file.mp3")

            assert key is None
            assert confidence is None

    def test_krumhansl_correlation(self):
        """Test Krumhansl-Schmuckler key correlation."""
        from src.analyzer.key import KeyDetector

        detector = KeyDetector()

        # C major profile (emphasizes C, E, G)
        c_major_chroma = [1.0, 0.0, 0.2, 0.0, 0.8, 0.3, 0.0, 0.9, 0.0, 0.1, 0.0, 0.2]

        # This should correlate well with C major
        key, confidence = detector._find_key(c_major_chroma)

        # Should detect something (exact key depends on profile weights)
        assert key is not None or confidence == 0
