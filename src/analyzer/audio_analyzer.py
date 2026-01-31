"""Unified audio analyzer combining BPM, key, and energy analysis."""

import logging
from typing import Optional

from src.analyzer.bpm import BPMDetector
from src.analyzer.energy import EnergyAnalyzer
from src.analyzer.key import KeyDetector
from src.models import AudioAnalysis

logger = logging.getLogger(__name__)


class AudioAnalyzer:
    """Performs comprehensive audio analysis.

    Combines BPM detection, key detection, and energy analysis
    into a single analysis pass for efficiency.
    """

    def __init__(self) -> None:
        """Initialize audio analyzer with all detection components."""
        self.bpm_detector = BPMDetector()
        self.key_detector = KeyDetector()
        self.energy_analyzer = EnergyAnalyzer()

    def analyze(self, file_path: str) -> Optional[AudioAnalysis]:
        """Analyze an audio file for all properties.

        Args:
            file_path: Path to audio file.

        Returns:
            AudioAnalysis object with all detected properties,
            or None if analysis completely fails.
        """
        logger.info(f"Analyzing audio: {file_path}")

        # BPM detection
        bpm, bpm_confidence = self.bpm_detector.detect_bpm(file_path)
        logger.debug(f"BPM: {bpm} (confidence: {bpm_confidence})")

        # Key detection
        key, key_confidence = self.key_detector.detect_key(file_path)
        logger.debug(f"Key: {key} (confidence: {key_confidence})")

        # Energy analysis
        intensity, energy_profile = self.energy_analyzer.analyze(file_path)
        logger.debug(f"Intensity: {intensity}/10")

        # Return analysis even with partial results
        analysis = AudioAnalysis(
            song_id=0,  # Will be set by caller
            bpm=bpm,
            bpm_confidence=bpm_confidence,
            key=key,
            key_confidence=key_confidence,
            intensity=intensity,
            energy_profile=energy_profile,
        )

        logger.info(
            f"Analysis complete: BPM={bpm}, Key={key}, Intensity={intensity}"
        )
        return analysis
