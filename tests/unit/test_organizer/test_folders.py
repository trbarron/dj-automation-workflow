"""Tests for BPM folder organization."""

import os
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest


class TestFolderOrganizer:
    """Tests for FolderOrganizer class."""

    @pytest.fixture
    def mock_config(self):
        """Create mock config for tests."""
        config = MagicMock()
        config.music_path = Path(tempfile.mkdtemp())
        config.bpm_bucket_size = 5
        return config

    def test_get_bpm_folder_returns_correct_bucket(self, mock_config):
        """Test that BPM values are bucketed correctly."""
        from src.organizer.folders import FolderOrganizer

        organizer = FolderOrganizer(mock_config)

        # Test various BPM values
        assert organizer.get_bpm_folder(127.5) == "125-130"
        assert organizer.get_bpm_folder(125.0) == "125-130"
        assert organizer.get_bpm_folder(129.9) == "125-130"
        assert organizer.get_bpm_folder(130.0) == "130-135"
        assert organizer.get_bpm_folder(128) == "125-130"

    def test_sanitize_filename_removes_invalid_chars(self, mock_config):
        """Test that invalid filename characters are removed."""
        from src.organizer.folders import FolderOrganizer

        organizer = FolderOrganizer(mock_config)

        # Test various filename sanitization cases
        assert organizer.sanitize_filename("Test Song") == "Test Song"
        assert organizer.sanitize_filename("Artist - Song/Name") == "Artist - Song_Name"
        assert organizer.sanitize_filename("Song: The Remix") == "Song_ The Remix"
        # Multiple adjacent invalid chars collapse to single underscore
        assert organizer.sanitize_filename("Test<>File") == "Test_File"
        assert "/" not in organizer.sanitize_filename("Path/With/Slashes")

    def test_sanitize_filename_limits_length(self, mock_config):
        """Test that long filenames are truncated."""
        from src.organizer.folders import FolderOrganizer

        organizer = FolderOrganizer(mock_config)

        long_name = "A" * 300
        sanitized = organizer.sanitize_filename(long_name)

        # Should be limited to reasonable length (255 - extension space)
        assert len(sanitized) <= 200

    def test_move_to_bpm_folder_creates_directory(self, mock_config):
        """Test that BPM folders are created when moving files."""
        from src.organizer.folders import FolderOrganizer

        organizer = FolderOrganizer(mock_config)

        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
            f.write(b"fake mp3 data")
            temp_path = f.name

        try:
            new_path = organizer.move_to_bpm_folder(
                temp_path,
                bpm=128.0,
                title="Test Song",
                artist="Test Artist"
            )

            assert new_path is not None
            assert Path(new_path).exists()
            assert "125-130" in new_path
            assert "Test Artist - Test Song" in new_path
        finally:
            # Cleanup
            if Path(new_path).exists():
                Path(new_path).unlink()
            if Path(temp_path).exists():
                Path(temp_path).unlink()

    def test_move_to_bpm_folder_handles_missing_artist(self, mock_config):
        """Test moving files without artist information."""
        from src.organizer.folders import FolderOrganizer

        organizer = FolderOrganizer(mock_config)

        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
            f.write(b"fake mp3 data")
            temp_path = f.name

        try:
            new_path = organizer.move_to_bpm_folder(
                temp_path,
                bpm=140.0,
                title="Unknown Track",
                artist=None
            )

            assert new_path is not None
            assert Path(new_path).exists()
            assert "140-145" in new_path
            # Should just use title when no artist
            assert "Unknown Track" in new_path
        finally:
            if Path(new_path).exists():
                Path(new_path).unlink()
            if Path(temp_path).exists():
                Path(temp_path).unlink()

    def test_move_to_bpm_folder_handles_duplicate_names(self, mock_config):
        """Test that duplicate filenames get numbered."""
        from src.organizer.folders import FolderOrganizer

        organizer = FolderOrganizer(mock_config)

        # Create two files to move
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f1:
            f1.write(b"fake mp3 data 1")
            temp_path1 = f1.name

        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f2:
            f2.write(b"fake mp3 data 2")
            temp_path2 = f2.name

        paths = []
        try:
            # Move first file
            path1 = organizer.move_to_bpm_folder(
                temp_path1, bpm=128.0, title="Same Song", artist="Same Artist"
            )
            paths.append(path1)

            # Move second file with same name
            path2 = organizer.move_to_bpm_folder(
                temp_path2, bpm=128.0, title="Same Song", artist="Same Artist"
            )
            paths.append(path2)

            # Both should exist but have different names
            assert Path(path1).exists()
            assert Path(path2).exists()
            assert path1 != path2
        finally:
            for p in paths:
                if p and Path(p).exists():
                    Path(p).unlink()

    def test_move_to_bpm_folder_handles_zero_bpm(self, mock_config):
        """Test handling of zero or invalid BPM."""
        from src.organizer.folders import FolderOrganizer

        organizer = FolderOrganizer(mock_config)

        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
            f.write(b"fake mp3 data")
            temp_path = f.name

        try:
            # Zero BPM should go to "unknown" folder or similar
            new_path = organizer.move_to_bpm_folder(
                temp_path, bpm=0.0, title="Test", artist="Artist"
            )

            assert new_path is not None
            assert Path(new_path).exists()
            # Should be in an "unknown" or similar bucket
            assert "unknown" in new_path.lower() or "0-" in new_path
        finally:
            if new_path and Path(new_path).exists():
                Path(new_path).unlink()
            if Path(temp_path).exists():
                Path(temp_path).unlink()
