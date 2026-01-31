"""Musical key detection using Krumhansl-Schmuckler algorithm."""

import logging
from typing import List, Optional, Tuple

import numpy as np

logger = logging.getLogger(__name__)

# Try to import aubio for pitch analysis
try:
    import aubio

    AUBIO_AVAILABLE = True
except ImportError:
    AUBIO_AVAILABLE = False
    logger.warning("aubio not available - key detection disabled")


class KeyDetector:
    """Detects musical key from audio using Krumhansl-Schmuckler algorithm.

    Uses pitch class profiles (chroma features) correlated against
    major and minor key profiles to determine the most likely key.
    """

    # All 24 major and minor keys
    KEY_NAMES = [
        "C",
        "C#",
        "D",
        "D#",
        "E",
        "F",
        "F#",
        "G",
        "G#",
        "A",
        "A#",
        "B",
        "Cm",
        "C#m",
        "Dm",
        "D#m",
        "Em",
        "Fm",
        "F#m",
        "Gm",
        "G#m",
        "Am",
        "A#m",
        "Bm",
    ]

    # Alternative names with flats
    KEY_ALIASES = {
        "C#": "Db",
        "D#": "Eb",
        "F#": "Gb",
        "G#": "Ab",
        "A#": "Bb",
        "C#m": "Dbm",
        "D#m": "Ebm",
        "F#m": "Gbm",
        "G#m": "Abm",
        "A#m": "Bbm",
    }

    # Krumhansl-Schmuckler key profiles
    # Major key profile (correlation weights for each pitch class)
    MAJOR_PROFILE = np.array(
        [6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88]
    )

    # Minor key profile
    MINOR_PROFILE = np.array(
        [6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17]
    )

    def __init__(self, sample_rate: int = 44100, hop_size: int = 512) -> None:
        """Initialize key detector.

        Args:
            sample_rate: Audio sample rate.
            hop_size: Number of samples between analysis frames.
        """
        self.sample_rate = sample_rate
        self.hop_size = hop_size

    def detect_key(self, file_path: str) -> Tuple[Optional[str], Optional[float]]:
        """Detect musical key from an audio file.

        Args:
            file_path: Path to audio file.

        Returns:
            Tuple of (key_name, confidence) or (None, None) on error.
            Key name is like "Am", "C", "F#m", etc.
            Confidence is 0.0-1.0.
        """
        if not AUBIO_AVAILABLE:
            logger.warning("Key detection unavailable - aubio not installed")
            return None, None

        try:
            chroma = self._analyze_pitch_classes(file_path)
            return self._find_key(chroma)

        except Exception as e:
            logger.error(f"Key detection failed for {file_path}: {e}")
            return None, None

    def _analyze_pitch_classes(self, file_path: str) -> List[float]:
        """Analyze pitch class distribution from audio.

        Args:
            file_path: Path to audio file.

        Returns:
            List of 12 values representing pitch class energy (C to B).
        """
        source = aubio.source(file_path, self.sample_rate, self.hop_size)
        actual_sample_rate = source.samplerate

        # Use aubio's pitch detection
        pitch_detector = aubio.pitch("yin", 2048, self.hop_size, actual_sample_rate)
        pitch_detector.set_unit("midi")
        pitch_detector.set_tolerance(0.8)

        # Accumulate pitch class histogram
        chroma = np.zeros(12)

        while True:
            samples, read = source()
            midi_pitch = pitch_detector(samples)[0]

            # Only count confident pitches (non-zero)
            if midi_pitch > 0:
                pitch_class = int(round(midi_pitch)) % 12
                confidence = pitch_detector.get_confidence()
                chroma[pitch_class] += confidence

            if read < self.hop_size:
                break

        # Normalize
        total = np.sum(chroma)
        if total > 0:
            chroma = chroma / total

        return chroma.tolist()

    def _find_key(self, chroma: List[float]) -> Tuple[Optional[str], Optional[float]]:
        """Find best matching key using Krumhansl-Schmuckler algorithm.

        Args:
            chroma: 12-element pitch class distribution.

        Returns:
            Tuple of (key_name, confidence).
        """
        chroma_array = np.array(chroma)

        # Check for empty chroma
        if np.sum(chroma_array) == 0:
            return None, 0.0

        best_key = None
        best_correlation = -1.0
        correlations = []

        # Test all 24 keys (12 major + 12 minor)
        for i in range(12):
            # Rotate chroma to align with key root
            rotated = np.roll(chroma_array, -i)

            # Correlate with major profile
            major_corr = np.corrcoef(rotated, self.MAJOR_PROFILE)[0, 1]
            if np.isnan(major_corr):
                major_corr = 0.0
            correlations.append((self.KEY_NAMES[i], major_corr))

            if major_corr > best_correlation:
                best_correlation = major_corr
                best_key = self.KEY_NAMES[i]

            # Correlate with minor profile
            minor_corr = np.corrcoef(rotated, self.MINOR_PROFILE)[0, 1]
            if np.isnan(minor_corr):
                minor_corr = 0.0
            correlations.append((self.KEY_NAMES[i + 12], minor_corr))

            if minor_corr > best_correlation:
                best_correlation = minor_corr
                best_key = self.KEY_NAMES[i + 12]

        # Convert correlation to confidence (0-1 range)
        # Correlation ranges from -1 to 1, map to 0-1
        confidence = (best_correlation + 1) / 2

        logger.debug(f"Detected key {best_key} (confidence: {confidence:.2f})")
        return best_key, round(confidence, 2)


def is_available() -> bool:
    """Check if key detection is available.

    Returns:
        True if aubio is installed.
    """
    return AUBIO_AVAILABLE
