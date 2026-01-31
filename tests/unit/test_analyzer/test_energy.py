"""Tests for energy analysis."""

from unittest.mock import MagicMock, patch

import pytest


class TestEnergyAnalyzer:
    """Tests for EnergyAnalyzer class."""

    def test_analyze_returns_intensity_and_profile(self):
        """Test that analyze returns intensity and energy profile."""
        from src.analyzer.energy import EnergyAnalyzer

        analyzer = EnergyAnalyzer()

        with patch.object(analyzer, "_calculate_rms_energy") as mock_rms:
            # Mock energy values
            mock_rms.return_value = [0.3, 0.5, 0.7, 0.9, 0.8, 0.6]

            intensity, profile = analyzer.analyze("/path/to/audio.mp3")

            assert 1 <= intensity <= 10
            assert profile is not None
            assert len(profile) > 0

    def test_intensity_scale_low_energy(self):
        """Test that low energy audio gets low intensity rating."""
        from src.analyzer.energy import EnergyAnalyzer

        analyzer = EnergyAnalyzer()

        # Low energy values
        energy_values = [0.05, 0.08, 0.06, 0.07]
        intensity = analyzer._energy_to_intensity(energy_values)

        assert 1 <= intensity <= 4  # Should be low

    def test_intensity_scale_high_energy(self):
        """Test that high energy audio gets high intensity rating."""
        from src.analyzer.energy import EnergyAnalyzer

        analyzer = EnergyAnalyzer()

        # High energy values
        energy_values = [0.8, 0.9, 0.85, 0.95]
        intensity = analyzer._energy_to_intensity(energy_values)

        assert 7 <= intensity <= 10  # Should be high

    def test_profile_is_normalized(self):
        """Test that energy profile values are between 0 and 1."""
        from src.analyzer.energy import EnergyAnalyzer

        analyzer = EnergyAnalyzer()

        raw_energy = [0.001, 0.5, 1.0, 2.0]
        normalized = analyzer._normalize_profile(raw_energy)

        for value in normalized:
            assert 0.0 <= value <= 1.0

    def test_analyze_handles_error(self):
        """Test that errors return default values."""
        from src.analyzer.energy import EnergyAnalyzer

        analyzer = EnergyAnalyzer()

        with patch.object(analyzer, "_calculate_rms_energy") as mock_rms:
            mock_rms.side_effect = Exception("File not found")

            intensity, profile = analyzer.analyze("/nonexistent/file.mp3")

            assert intensity == 5  # Default middle intensity
            assert profile is None
