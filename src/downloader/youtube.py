"""YouTube download functionality using yt-dlp."""

import logging
import re
import time
from pathlib import Path
from typing import TYPE_CHECKING, Optional

import yt_dlp

from src.models import Song, SongStatus

if TYPE_CHECKING:
    from src.config import Config

logger = logging.getLogger(__name__)


def extract_youtube_id(url: str) -> Optional[str]:
    """Extract YouTube video ID from URL.

    Args:
        url: YouTube URL in various formats.

    Returns:
        11-character video ID or None if not found.
    """
    patterns = [
        r"(?:youtube\.com/watch\?v=|youtu\.be/)([a-zA-Z0-9_-]{11})",
        r"youtube\.com/embed/([a-zA-Z0-9_-]{11})",
    ]

    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)

    return None


class YouTubeDownloader:
    """Downloads audio from YouTube using yt-dlp.

    Handles search, download, and conversion to MP3.
    """

    def __init__(self, config: "Config") -> None:
        """Initialize downloader with configuration.

        Args:
            config: Application configuration.
        """
        self.config = config
        self.max_retries = config.max_retries
        self.max_duration = config.max_song_duration

        # yt-dlp options for audio extraction
        self._ydl_opts = {
            "format": "bestaudio/best",
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "320",
                }
            ],
            "quiet": True,
            "no_warnings": True,
            "extract_flat": False,
        }

        self._ydl = yt_dlp.YoutubeDL(self._ydl_opts)

    def search(self, query: str) -> Optional[dict]:
        """Search YouTube for a song and return video info.

        Args:
            query: Search query (song name, artist, etc.)

        Returns:
            Video info dict with id, title, duration, webpage_url.
            None if no results found.
        """
        search_query = f"ytsearch1:{query}"

        try:
            logger.info(f"Searching YouTube: {query}")

            result = self._ydl.extract_info(search_query, download=False)

            if not result or "entries" not in result or not result["entries"]:
                logger.warning(f"No results for: {query}")
                return None

            video = result["entries"][0]

            # Check duration limit
            duration = video.get("duration", 0)
            if not self._is_valid_duration(duration):
                logger.warning(f"Song too long ({duration}s): {video.get('title')}")
                return None

            return {
                "id": video["id"],
                "title": video.get("title", "Unknown"),
                "duration": duration,
                "webpage_url": video.get("webpage_url", f"https://www.youtube.com/watch?v={video['id']}"),
            }

        except Exception as e:
            logger.error(f"Search failed: {e}")
            return None

    def download(self, video_info: dict, output_dir: str) -> Optional[Song]:
        """Download audio from YouTube video.

        Args:
            video_info: Video info dict from search().
            output_dir: Directory to save the downloaded file.

        Returns:
            Song object with file path, or None on failure.
        """
        video_id = video_info["id"]
        title = video_info["title"]

        # Parse title for artist
        parsed_title, artist = self._parse_title(title)

        # Clean filename
        safe_filename = self._sanitize_filename(title)
        output_path = Path(output_dir) / f"{safe_filename}.mp3"

        # Set output template
        ydl_opts = {
            **self._ydl_opts,
            "outtmpl": str(output_path.with_suffix("")),  # yt-dlp adds extension
        }

        for attempt in range(self.max_retries):
            try:
                logger.info(f"Downloading: {title} (attempt {attempt + 1})")

                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    ydl.download([video_info["webpage_url"]])

                # Find the downloaded file (might have different extension)
                for ext in [".mp3", ".m4a", ".webm", ".opus"]:
                    potential_file = output_path.with_suffix(ext)
                    if potential_file.exists():
                        # If not mp3, the postprocessor should have converted it
                        # Look for the mp3 version
                        mp3_file = output_path.with_suffix(".mp3")
                        if mp3_file.exists():
                            output_path = mp3_file
                            break
                        elif potential_file.exists():
                            output_path = potential_file
                            break

                if not output_path.exists():
                    # Try without our suffix manipulation
                    for f in Path(output_dir).glob(f"{safe_filename}*"):
                        if f.suffix in [".mp3", ".m4a", ".webm"]:
                            output_path = f
                            break

                if not output_path.exists():
                    logger.error(f"Downloaded file not found: {output_path}")
                    continue

                logger.info(f"Downloaded: {output_path}")

                return Song(
                    title=parsed_title,
                    artist=artist,
                    duration_sec=video_info["duration"],
                    youtube_url=video_info["webpage_url"],
                    youtube_id=video_id,
                    file_path=str(output_path),
                    status=SongStatus.DOWNLOADED,
                )

            except Exception as e:
                logger.error(f"Download attempt {attempt + 1} failed: {e}")
                if attempt < self.max_retries - 1:
                    time.sleep(2 ** attempt)  # Exponential backoff

        return None

    def _parse_title(self, title: str) -> tuple[str, Optional[str]]:
        """Parse song title to extract artist and song name.

        Args:
            title: Video title from YouTube.

        Returns:
            Tuple of (song_title, artist) where artist may be None.
        """
        # Common separators: " - ", " – ", " — "
        separators = [" - ", " – ", " — ", " | "]

        for sep in separators:
            if sep in title:
                parts = title.split(sep, 1)
                if len(parts) == 2:
                    artist = parts[0].strip()
                    song_title = parts[1].strip()

                    # Remove common suffixes
                    for suffix in ["(Official Video)", "(Official Audio)", "(Lyrics)",
                                   "[Official Video]", "[Official Audio]", "(HD)", "[HD]"]:
                        song_title = song_title.replace(suffix, "").strip()
                        artist = artist.replace(suffix, "").strip()

                    return song_title, artist

        return title, None

    def _sanitize_filename(self, filename: str) -> str:
        """Sanitize filename for filesystem compatibility.

        Args:
            filename: Original filename.

        Returns:
            Safe filename.
        """
        # Remove/replace unsafe characters
        unsafe_chars = '<>:"/\\|?*'
        for char in unsafe_chars:
            filename = filename.replace(char, "")

        # Replace multiple spaces
        filename = re.sub(r"\s+", " ", filename)

        # Limit length
        if len(filename) > 200:
            filename = filename[:200]

        return filename.strip()

    def _is_valid_duration(self, duration: int) -> bool:
        """Check if duration is within allowed limit.

        Args:
            duration: Duration in seconds.

        Returns:
            True if valid, False if too long.
        """
        return duration <= self.max_duration
