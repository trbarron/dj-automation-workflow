"""BPM folder organization for audio files."""

import logging
import re
import shutil
from pathlib import Path
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from src.config import Config

logger = logging.getLogger(__name__)


class FolderOrganizer:
    """Organizes audio files into BPM-based folders.

    Files are moved from the processing directory to folders
    named by BPM range (e.g., "125-130", "130-135").
    """

    # Characters not allowed in filenames
    INVALID_CHARS = r'[<>:"/\\|?*]'

    # Maximum filename length (excluding extension)
    MAX_FILENAME_LENGTH = 200

    def __init__(self, config: "Config") -> None:
        """Initialize folder organizer.

        Args:
            config: Application configuration.
        """
        self.config = config
        self.music_path = config.music_path
        self.bucket_size = config.bpm_bucket_size

    def get_bpm_folder(self, bpm: float) -> str:
        """Get the folder name for a given BPM.

        Args:
            bpm: The BPM value.

        Returns:
            Folder name like "125-130".
        """
        if bpm <= 0:
            return "unknown"

        # Calculate bucket start
        bucket_start = int(bpm // self.bucket_size) * self.bucket_size
        bucket_end = bucket_start + self.bucket_size

        return f"{bucket_start}-{bucket_end}"

    def sanitize_filename(self, filename: str) -> str:
        """Sanitize a filename by removing invalid characters.

        Args:
            filename: The filename to sanitize.

        Returns:
            Sanitized filename safe for filesystem use.
        """
        # Replace invalid characters with underscore
        sanitized = re.sub(self.INVALID_CHARS, "_", filename)

        # Replace multiple underscores with single
        sanitized = re.sub(r"_+", "_", sanitized)

        # Remove leading/trailing whitespace and underscores
        sanitized = sanitized.strip().strip("_")

        # Truncate if too long
        if len(sanitized) > self.MAX_FILENAME_LENGTH:
            sanitized = sanitized[: self.MAX_FILENAME_LENGTH]

        return sanitized

    def move_to_bpm_folder(
        self,
        source_path: str,
        bpm: float,
        title: str,
        artist: Optional[str] = None,
    ) -> Optional[str]:
        """Move an audio file to its BPM folder.

        Args:
            source_path: Current file path.
            bpm: Detected BPM.
            title: Song title.
            artist: Optional artist name.

        Returns:
            New file path, or None on failure.
        """
        source = Path(source_path)

        if not source.exists():
            logger.error(f"Source file not found: {source_path}")
            return None

        # Build destination path
        bpm_folder = self.get_bpm_folder(bpm)
        dest_dir = self.music_path / bpm_folder

        # Create folder if needed
        dest_dir.mkdir(parents=True, exist_ok=True)

        # Build filename
        if artist:
            base_name = f"{artist} - {title}"
        else:
            base_name = title

        base_name = self.sanitize_filename(base_name)
        extension = source.suffix

        # Handle duplicates by adding number suffix
        dest_path = dest_dir / f"{base_name}{extension}"
        counter = 1

        while dest_path.exists():
            counter += 1
            dest_path = dest_dir / f"{base_name} ({counter}){extension}"

        try:
            shutil.move(str(source), str(dest_path))
            logger.info(f"Moved {source.name} to {dest_path}")
            return str(dest_path)

        except OSError as e:
            logger.error(f"Failed to move {source_path} to {dest_path}: {e}")
            return None
