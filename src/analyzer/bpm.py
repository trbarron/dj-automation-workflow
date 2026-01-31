"""BPM detection using aubio."""

import logging
from typing import Tuple

logger = logging.getLogger(__name__)

# Try to import aubio, handle if not available
try:
    import aubio

    AUBIO_AVAILABLE = True
except ImportError:
    AUBIO_AVAILABLE = False
    logger.warning("aubio not available - BPM detection disabled")


class BPMDetector:
    """Detects BPM (tempo) from audio files using aubio.

    Uses aubio's tempo detection which is efficient enough
    for Raspberry Pi Zero 2 W deployment.
    """

    # Valid BPM range for DJ music
    MIN_BPM = 60
    MAX_BPM = 180

    def __init__(self, sample_rate: int = 44100, hop_size: int = 512) -> None:
        """Initialize BPM detector.

        Args:
            sample_rate: Audio sample rate.
            hop_size: Number of samples between analysis frames.
        """
        self.sample_rate = sample_rate
        self.hop_size = hop_size

    def detect_bpm(self, file_path: str) -> Tuple[float, float]:
        """Detect BPM from an audio file.

        Args:
            file_path: Path to audio file.

        Returns:
            Tuple of (bpm, confidence) where confidence is 0.0-1.0.
            Returns (0.0, 0.0) on error.
        """
        if not AUBIO_AVAILABLE:
            logger.warning("BPM detection unavailable - aubio not installed")
            return 0.0, 0.0

        try:
            # Open audio source
            source = aubio.source(file_path, self.sample_rate, self.hop_size)
            actual_sample_rate = source.samplerate

            # Create tempo detector
            tempo = aubio.tempo("default", 1024, self.hop_size, actual_sample_rate)

            # Process audio in chunks
            beats = []
            total_frames = 0

            while True:
                samples, read = source()
                is_beat = tempo(samples)
                if is_beat:
                    beat_time = total_frames / float(actual_sample_rate)
                    beats.append(beat_time)
                total_frames += read
                if read < self.hop_size:
                    break

            # Get BPM from tempo detector
            bpm = tempo.get_bpm()
            confidence = tempo.get_confidence()

            # Normalize to valid DJ range
            bpm = self._normalize_bpm(bpm)

            logger.debug(f"Detected BPM {bpm} (confidence: {confidence}) for {file_path}")
            return bpm, min(confidence, 1.0)

        except Exception as e:
            logger.error(f"BPM detection failed for {file_path}: {e}")
            return 0.0, 0.0

    def _normalize_bpm(self, bpm: float) -> float:
        """Normalize BPM to DJ-friendly range (60-180).

        Doubles or halves BPM to fit within range since
        tempo detection can return half or double time.

        Args:
            bpm: Raw BPM value.

        Returns:
            BPM normalized to 60-180 range.
        """
        if bpm <= 0:
            return 0.0

        # Double if too slow
        while bpm < self.MIN_BPM:
            bpm *= 2

        # Halve if too fast
        while bpm > self.MAX_BPM:
            bpm /= 2

        return round(bpm, 1)


def is_available() -> bool:
    """Check if BPM detection is available.

    Returns:
        True if aubio is installed.
    """
    return AUBIO_AVAILABLE
