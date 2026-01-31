"""Tests for YouTube downloader."""

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest


class TestYouTubeDownloader:
    """Tests for YouTubeDownloader class."""

    @pytest.fixture
    def mock_config(self, temp_dir: Path):
        """Create mock config."""
        config = MagicMock()
        config.max_retries = 3
        config.max_song_duration = 3600
        config.processing_path = temp_dir / "processing"
        config.processing_path.mkdir(parents=True, exist_ok=True)
        return config

    def test_search_returns_video_info(self, mock_config):
        """Test that search returns video information."""
        from src.downloader.youtube import YouTubeDownloader

        downloader = YouTubeDownloader(mock_config)

        # Mock yt-dlp extract_info
        with patch.object(downloader, "_ydl") as mock_ydl:
            mock_ydl.extract_info.return_value = {
                "entries": [
                    {
                        "id": "test123",
                        "title": "Test Artist - Test Song",
                        "duration": 180,
                        "webpage_url": "https://www.youtube.com/watch?v=test123",
                    }
                ]
            }

            result = downloader.search("test artist test song")

            assert result is not None
            assert result["id"] == "test123"
            assert "Test Song" in result["title"]

    def test_search_no_results(self, mock_config):
        """Test search with no results returns None."""
        from src.downloader.youtube import YouTubeDownloader

        downloader = YouTubeDownloader(mock_config)

        with patch.object(downloader, "_ydl") as mock_ydl:
            mock_ydl.extract_info.return_value = {"entries": []}

            result = downloader.search("nonexistent song xyz")

            assert result is None

    def test_parse_title_artist(self, mock_config):
        """Test parsing artist from title."""
        from src.downloader.youtube import YouTubeDownloader

        downloader = YouTubeDownloader(mock_config)

        # Standard format
        title, artist = downloader._parse_title("Artist Name - Song Title")
        assert artist == "Artist Name"
        assert title == "Song Title"

        # No separator
        title, artist = downloader._parse_title("Just A Song Title")
        assert artist is None
        assert title == "Just A Song Title"

    def test_download_creates_song(self, mock_config, temp_dir):
        """Test that download creates a Song object."""
        from src.downloader.youtube import YouTubeDownloader

        downloader = YouTubeDownloader(mock_config)

        video_info = {
            "id": "dQw4w9WgXcQ",  # Valid 11-char YouTube ID
            "title": "Test Artist - Test Song",
            "duration": 180,
            "webpage_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        }

        # Mock yt_dlp.YoutubeDL context manager
        mock_ydl_instance = MagicMock()
        mock_ydl_instance.download.return_value = 0

        with patch("yt_dlp.YoutubeDL") as mock_ydl_class:
            mock_ydl_class.return_value.__enter__ = MagicMock(return_value=mock_ydl_instance)
            mock_ydl_class.return_value.__exit__ = MagicMock(return_value=False)

            # Create fake downloaded file with sanitized name
            expected_file = temp_dir / "Test Artist - Test Song.mp3"
            expected_file.touch()

            song = downloader.download(video_info, str(temp_dir))

            assert song is not None
            assert song.youtube_id == "dQw4w9WgXcQ"
            assert song.duration_sec == 180

    def test_duration_limit(self, mock_config):
        """Test that songs over duration limit are rejected."""
        from src.downloader.youtube import YouTubeDownloader

        mock_config.max_song_duration = 600  # 10 minutes

        downloader = YouTubeDownloader(mock_config)

        video_info = {
            "id": "long123",
            "title": "Very Long Song",
            "duration": 7200,  # 2 hours
            "webpage_url": "https://www.youtube.com/watch?v=long123",
        }

        # Should not download
        assert downloader._is_valid_duration(video_info["duration"]) is False


class TestVideoInfoParsing:
    """Tests for video info parsing helpers."""

    def test_extract_youtube_id_from_url(self):
        """Test extracting YouTube ID from various URL formats."""
        from src.downloader.youtube import extract_youtube_id

        # Standard watch URL
        assert extract_youtube_id("https://www.youtube.com/watch?v=dQw4w9WgXcQ") == "dQw4w9WgXcQ"

        # Short URL
        assert extract_youtube_id("https://youtu.be/dQw4w9WgXcQ") == "dQw4w9WgXcQ"

        # With extra params
        assert extract_youtube_id(
            "https://www.youtube.com/watch?v=dQw4w9WgXcQ&list=PLtest"
        ) == "dQw4w9WgXcQ"

        # Invalid URL
        assert extract_youtube_id("not a url") is None
