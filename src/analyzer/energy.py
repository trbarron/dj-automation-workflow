"""Energy and intensity analysis for audio files."""

import logging
from typing import List, Optional, Tuple

import numpy as np

logger = logging.getLogger(__name__)

# Try to import aubio for audio loading
try:
    import aubio

    AUBIO_AVAILABLE = True
except ImportError:
    AUBIO_AVAILABLE = False
    logger.warning("aubio not available - energy analysis disabled")


class EnergyAnalyzer:
    """Analyzes energy levels and intensity of audio files.

    Calculates RMS energy across the track to determine:
    - Overall intensity rating (1-10 scale)
    - Energy profile (time-series of energy levels)
    """

    # Intensity mapping thresholds (RMS values)
    INTENSITY_THRESHOLDS = [
        0.02,  # 1 - Very quiet
        0.04,  # 2
        0.06,  # 3
        0.10,  # 4
        0.15,  # 5 - Medium
        0.22,  # 6
        0.30,  # 7
        0.40,  # 8
        0.55,  # 9
        # 10 - Maximum energy (anything above 0.55)
    ]

    def __init__(
        self, sample_rate: int = 44100, hop_size: int = 512, segment_duration: float = 1.0
    ) -> None:
        """Initialize energy analyzer.

        Args:
            sample_rate: Audio sample rate.
            hop_size: Number of samples between analysis frames.
            segment_duration: Duration in seconds for energy profile segments.
        """
        self.sample_rate = sample_rate
        self.hop_size = hop_size
        self.segment_duration = segment_duration

    def analyze(self, file_path: str) -> Tuple[int, Optional[List[float]]]:
        """Analyze energy levels of an audio file.

        Args:
            file_path: Path to audio file.

        Returns:
            Tuple of (intensity, energy_profile).
            - intensity: 1-10 rating of overall energy
            - energy_profile: List of normalized energy values over time
            Returns (5, None) on error (middle intensity as default).
        """
        if not AUBIO_AVAILABLE:
            logger.warning("Energy analysis unavailable - aubio not installed")
            return 5, None

        try:
            energy_values = self._calculate_rms_energy(file_path)

            if not energy_values:
                return 5, None

            intensity = self._energy_to_intensity(energy_values)
            profile = self._normalize_profile(energy_values)

            logger.debug(f"Analyzed energy for {file_path}: intensity={intensity}")
            return intensity, profile

        except Exception as e:
            logger.error(f"Energy analysis failed for {file_path}: {e}")
            return 5, None

    def _calculate_rms_energy(self, file_path: str) -> List[float]:
        """Calculate RMS energy over time segments.

        Args:
            file_path: Path to audio file.

        Returns:
            List of RMS energy values for each segment.
        """
        source = aubio.source(file_path, self.sample_rate, self.hop_size)
        actual_sample_rate = source.samplerate

        # Samples per segment
        samples_per_segment = int(self.segment_duration * actual_sample_rate)
        frames_per_segment = samples_per_segment // self.hop_size

        energy_values = []
        current_segment_rms = []

        while True:
            samples, read = source()

            # Calculate RMS for this frame
            rms = np.sqrt(np.mean(samples**2))
            current_segment_rms.append(rms)

            # When segment is complete, compute average RMS
            if len(current_segment_rms) >= frames_per_segment:
                segment_energy = np.mean(current_segment_rms)
                energy_values.append(float(segment_energy))
                current_segment_rms = []

            if read < self.hop_size:
                break

        # Handle remaining samples
        if current_segment_rms:
            segment_energy = np.mean(current_segment_rms)
            energy_values.append(float(segment_energy))

        return energy_values

    def _energy_to_intensity(self, energy_values: List[float]) -> int:
        """Convert energy values to 1-10 intensity rating.

        Uses the mean energy to determine overall intensity.

        Args:
            energy_values: List of RMS energy values.

        Returns:
            Integer intensity from 1-10.
        """
        if not energy_values:
            return 5

        mean_energy = np.mean(energy_values)

        # Map to 1-10 scale based on thresholds
        intensity = 1
        for i, threshold in enumerate(self.INTENSITY_THRESHOLDS):
            if mean_energy >= threshold:
                intensity = i + 2
            else:
                break

        return min(intensity, 10)

    def _normalize_profile(self, energy_values: List[float]) -> List[float]:
        """Normalize energy profile to 0-1 range.

        Args:
            energy_values: Raw energy values.

        Returns:
            Normalized values between 0 and 1.
        """
        if not energy_values:
            return []

        arr = np.array(energy_values)
        max_val = np.max(arr)

        if max_val == 0:
            return [0.0] * len(energy_values)

        normalized = arr / max_val
        return [round(float(v), 3) for v in normalized]


def is_available() -> bool:
    """Check if energy analysis is available.

    Returns:
        True if aubio is installed.
    """
    return AUBIO_AVAILABLE
