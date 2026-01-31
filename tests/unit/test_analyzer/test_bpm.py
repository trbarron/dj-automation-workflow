"""Tests for BPM detection."""

from unittest.mock import MagicMock, patch

import pytest


class TestBPMDetector:
    """Tests for BPMDetector class."""

    def test_detect_bpm_returns_bpm_and_confidence(self):
        """Test that BPM detection returns BPM and confidence."""
        import numpy as np
        from src.analyzer.bpm import BPMDetector

        detector = BPMDetector()

        # Create mock aubio objects
        mock_source = MagicMock()
        mock_source.samplerate = 44100
        # Return samples followed by empty read to end loop
        mock_source.return_value = (np.zeros(512, dtype=np.float32), 512)
        mock_source.side_effect = [
            (np.zeros(512, dtype=np.float32), 512),
            (np.zeros(512, dtype=np.float32), 0),  # End of file
        ]

        mock_tempo = MagicMock()
        mock_tempo.return_value = 0  # Not a beat
        mock_tempo.get_bpm.return_value = 128.0
        mock_tempo.get_confidence.return_value = 0.95

        with patch("aubio.source", return_value=mock_source):
            with patch("aubio.tempo", return_value=mock_tempo):
                bpm, confidence = detector.detect_bpm("/path/to/audio.mp3")

                assert bpm is not None
                assert 60 <= bpm <= 180
                assert 0 <= confidence <= 1

    def test_normalize_bpm_doubles_low_bpm(self):
        """Test that BPM below 60 is doubled."""
        from src.analyzer.bpm import BPMDetector

        detector = BPMDetector()

        # 55 BPM should become 110 BPM
        normalized = detector._normalize_bpm(55)
        assert normalized == 110

    def test_normalize_bpm_halves_high_bpm(self):
        """Test that BPM above 180 is halved."""
        from src.analyzer.bpm import BPMDetector

        detector = BPMDetector()

        # 256 BPM should become 128 BPM
        normalized = detector._normalize_bpm(256)
        assert normalized == 128

    def test_normalize_bpm_keeps_valid_range(self):
        """Test that BPM in valid range is unchanged."""
        from src.analyzer.bpm import BPMDetector

        detector = BPMDetector()

        # 128 BPM should stay 128 BPM
        normalized = detector._normalize_bpm(128)
        assert normalized == 128

    def test_detect_bpm_handles_error(self):
        """Test that errors return default values."""
        from src.analyzer.bpm import BPMDetector

        detector = BPMDetector()

        with patch("src.analyzer.bpm.aubio") as mock_aubio:
            mock_aubio.source.side_effect = Exception("File not found")

            bpm, confidence = detector.detect_bpm("/nonexistent/file.mp3")

            # Should return defaults on error
            assert bpm == 0.0
            assert confidence == 0.0
