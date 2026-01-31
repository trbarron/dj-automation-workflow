"""Integration tests for BPM folder organization workflow."""

import tempfile
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from src.db import SongRepository, init_db
from src.models import AudioAnalysis, Song, SongStatus


@pytest.fixture
def temp_music_dir():
    """Create temporary music directory."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def mock_config(temp_music_dir):
    """Create mock config for tests."""
    config = MagicMock()
    config.music_path = temp_music_dir
    config.processing_path = temp_music_dir / "processing"
    config.bpm_bucket_size = 5
    config.processing_path.mkdir(exist_ok=True)
    return config


@pytest.fixture
def db_connection(test_db_path: Path):
    """Create test database connection."""
    conn = init_db(test_db_path)
    yield conn
    conn.close()


@pytest.fixture
def repository(db_connection) -> SongRepository:
    """Create repository with test database."""
    return SongRepository(db_connection)


class TestOrganizationWorkflow:
    """Integration tests for file organization."""

    def test_file_organized_after_analysis(self, mock_config, repository, temp_music_dir):
        """Test that files are moved to BPM folder after analysis."""
        from src.organizer.folders import FolderOrganizer

        organizer = FolderOrganizer(mock_config)

        # Create a fake audio file in processing
        processing_file = mock_config.processing_path / "test_song.mp3"
        processing_file.write_bytes(b"fake audio data")

        # Create song record
        song = Song(
            title="Test Song",
            artist="Test Artist",
            duration_sec=180,
            youtube_url="https://www.youtube.com/watch?v=test123",
            youtube_id="test123",
            file_path=str(processing_file),
            status=SongStatus.DOWNLOADED,
        )
        song = repository.create_song(song)

        # Move to BPM folder
        new_path = organizer.move_to_bpm_folder(
            str(processing_file),
            bpm=128.0,
            title=song.title,
            artist=song.artist,
        )

        # Update song in database
        song.file_path = new_path
        song.status = SongStatus.READY
        repository.update_song(song)

        # Verify file moved
        assert not processing_file.exists()
        assert Path(new_path).exists()
        assert "125-130" in new_path

        # Verify database updated
        retrieved = repository.get_song(song.id)
        assert retrieved.file_path == new_path
        assert retrieved.status == SongStatus.READY

    def test_bpm_query_returns_organized_songs(self, mock_config, repository, temp_music_dir):
        """Test that BPM range queries return correctly organized songs."""
        from src.organizer.folders import FolderOrganizer

        organizer = FolderOrganizer(mock_config)

        # Create multiple songs in different BPM ranges
        songs_data = [
            ("Song 1", "Artist A", 126.0),
            ("Song 2", "Artist B", 128.5),
            ("Song 3", "Artist C", 140.0),
        ]

        for title, artist, bpm in songs_data:
            # Create fake file
            processing_file = mock_config.processing_path / f"{title}.mp3"
            processing_file.write_bytes(b"fake audio data")

            # Create song
            song = Song(
                title=title,
                artist=artist,
                duration_sec=180,
                youtube_url=f"https://www.youtube.com/watch?v={title.replace(' ', '')}",
                youtube_id=title.replace(' ', ''),
                file_path=str(processing_file),
                status=SongStatus.DOWNLOADED,
            )
            song = repository.create_song(song)

            # Move to BPM folder
            new_path = organizer.move_to_bpm_folder(
                str(processing_file),
                bpm=bpm,
                title=title,
                artist=artist,
            )
            song.file_path = new_path
            song.status = SongStatus.READY
            repository.update_song(song)

            # Save analysis
            analysis = AudioAnalysis(
                song_id=song.id,
                bpm=bpm,
                bpm_confidence=0.95,
                intensity=7,
            )
            repository.save_analysis(analysis)

        # Query 125-130 BPM range
        results = repository.get_songs_by_bpm_range(125, 130)

        # Should return 2 songs (126.0 and 128.5)
        assert len(results) == 2
        bpms = [analysis.bpm for _, analysis in results]
        assert 126.0 in bpms
        assert 128.5 in bpms
        assert 140.0 not in bpms

        # Verify files exist in correct folders
        for song, analysis in results:
            assert Path(song.file_path).exists()
            assert "125-130" in song.file_path

    def test_folder_structure_matches_bpm_buckets(self, mock_config, temp_music_dir):
        """Test that folder structure matches BPM bucket configuration."""
        from src.organizer.folders import FolderOrganizer

        organizer = FolderOrganizer(mock_config)

        # Create files with different BPMs
        bpm_values = [110.0, 125.0, 128.0, 135.0, 145.0]

        paths = []
        for bpm in bpm_values:
            # Create fake file
            processing_file = mock_config.processing_path / f"song_{int(bpm)}.mp3"
            processing_file.write_bytes(b"fake audio data")

            new_path = organizer.move_to_bpm_folder(
                str(processing_file),
                bpm=bpm,
                title=f"Song {int(bpm)}",
                artist="Artist",
            )
            paths.append(new_path)

        # Verify folder structure
        expected_folders = {"110-115", "125-130", "135-140", "145-150"}
        actual_folders = {
            d.name for d in temp_music_dir.iterdir()
            if d.is_dir() and d.name != "processing"
        }

        assert expected_folders == actual_folders

        # Verify files are in correct folders
        for path in paths:
            assert Path(path).exists()
