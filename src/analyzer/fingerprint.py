"""Audio fingerprinting for duplicate detection."""

import logging
from typing import Optional

logger = logging.getLogger(__name__)

# Try to import acoustid, handle if not available
try:
    import acoustid

    ACOUSTID_AVAILABLE = True
except ImportError:
    ACOUSTID_AVAILABLE = False
    logger.warning("acoustid not available - fingerprinting disabled")


class Fingerprinter:
    """Generates and compares audio fingerprints using Chromaprint.

    Used for duplicate detection by comparing audio content
    regardless of filename or metadata differences.
    """

    def __init__(self) -> None:
        """Initialize fingerprinter."""
        if not ACOUSTID_AVAILABLE:
            logger.warning("Fingerprinter initialized but acoustid not available")

    def generate_fingerprint(self, file_path: str) -> Optional[str]:
        """Generate audio fingerprint for a file.

        Args:
            file_path: Path to audio file.

        Returns:
            Fingerprint string or None on failure.
        """
        if not ACOUSTID_AVAILABLE:
            return None

        try:
            duration, fingerprint = acoustid.fingerprint_file(file_path)
            logger.debug(f"Generated fingerprint for {file_path} (duration: {duration}s)")
            return fingerprint
        except Exception as e:
            logger.error(f"Fingerprint generation failed for {file_path}: {e}")
            return None

    def compare_fingerprints(self, fp1: str, fp2: str) -> float:
        """Compare two fingerprints for similarity.

        Args:
            fp1: First fingerprint.
            fp2: Second fingerprint.

        Returns:
            Similarity score from 0.0 (different) to 1.0 (identical).
        """
        if not fp1 or not fp2:
            return 0.0

        # For exact duplicates, fingerprints will be identical
        if fp1 == fp2:
            return 1.0

        # For near-duplicates, we'd need to decode and compare
        # the actual fingerprint data. For now, use simple comparison.
        # Real implementation would use chromaprint's compare function.

        # Simple Jaccard-like similarity on fingerprint strings
        # This is a simplification - real comparison uses bit matching
        set1 = set(fp1)
        set2 = set(fp2)

        intersection = len(set1 & set2)
        union = len(set1 | set2)

        if union == 0:
            return 0.0

        return intersection / union

    def is_duplicate(
        self, fp1: str, fp2: str, threshold: float = 0.8
    ) -> bool:
        """Check if two fingerprints represent the same audio.

        Args:
            fp1: First fingerprint.
            fp2: Second fingerprint.
            threshold: Similarity threshold for duplicate detection.

        Returns:
            True if fingerprints are similar enough to be duplicates.
        """
        similarity = self.compare_fingerprints(fp1, fp2)
        return similarity >= threshold


def is_available() -> bool:
    """Check if fingerprinting is available.

    Returns:
        True if acoustid/chromaprint is installed.
    """
    return ACOUSTID_AVAILABLE
