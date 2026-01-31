"""Integration tests for analysis workflow."""

import asyncio
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from src.db import SongRepository, init_db
from src.models import AudioAnalysis, Song, SongStatus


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


class TestAnalysisWorkflow:
    """Integration tests for audio analysis."""

    def test_analysis_saved_to_database(self, repository, sample_song_data):
        """Test that analysis results are saved to database."""
        # Create a song
        song = Song(
            **sample_song_data,
            file_path="/mnt/music/test.mp3",
            status=SongStatus.READY,
        )
        song = repository.create_song(song)

        # Create and save analysis
        analysis = AudioAnalysis(
            song_id=song.id,
            bpm=128.0,
            bpm_confidence=0.95,
            key="Am",
            key_confidence=0.80,
            intensity=7,
            energy_profile=[0.3, 0.5, 0.7, 0.9],
        )
        repository.save_analysis(analysis)

        # Retrieve and verify
        retrieved = repository.get_analysis(song.id)

        assert retrieved is not None
        assert retrieved.bpm == 128.0
        assert retrieved.key == "Am"
        assert retrieved.intensity == 7

    def test_analysis_with_song_query(self, repository):
        """Test retrieving songs with their analysis."""
        # Create song with analysis
        song = Song(
            title="Test Track",
            artist="Test Artist",
            duration_sec=180,
            youtube_url="https://www.youtube.com/watch?v=analysis123",
            youtube_id="analysis123",
            file_path="/mnt/music/125-130/test.mp3",
            status=SongStatus.READY,
        )
        song = repository.create_song(song)

        analysis = AudioAnalysis(
            song_id=song.id,
            bpm=127.5,
            bpm_confidence=0.92,
            key="Dm",
            key_confidence=0.75,
            intensity=8,
        )
        repository.save_analysis(analysis)

        # Query by BPM range
        results = repository.get_songs_by_bpm_range(125, 130)

        assert len(results) == 1
        retrieved_song, retrieved_analysis = results[0]
        assert retrieved_song.title == "Test Track"
        assert retrieved_analysis.bpm == 127.5
        assert retrieved_analysis.key == "Dm"

    def test_recent_songs_includes_analysis(self, repository):
        """Test that recent songs query includes analysis data."""
        # Create multiple songs
        for i in range(3):
            song = Song(
                title=f"Track {i}",
                artist="Artist",
                duration_sec=180,
                youtube_url=f"https://www.youtube.com/watch?v=recent{i}",
                youtube_id=f"recent{i}",
                file_path=f"/mnt/music/track{i}.mp3",
                status=SongStatus.READY,
            )
            song = repository.create_song(song)

            analysis = AudioAnalysis(
                song_id=song.id,
                bpm=120 + i * 5,
                bpm_confidence=0.9,
                key="Am",
                key_confidence=0.8,
                intensity=5 + i,
            )
            repository.save_analysis(analysis)

        # Get recent songs
        results = repository.get_recent_songs(limit=5)

        assert len(results) == 3
        for song, analysis in results:
            assert analysis is not None
            assert analysis.bpm > 0

    def test_analysis_update(self, repository, sample_song_data):
        """Test that analysis can be updated."""
        # Create song
        song = Song(
            **sample_song_data,
            file_path="/mnt/music/test.mp3",
            status=SongStatus.READY,
        )
        song = repository.create_song(song)

        # Create initial analysis
        analysis = AudioAnalysis(
            song_id=song.id,
            bpm=128.0,
            bpm_confidence=0.90,
            intensity=6,
        )
        repository.save_analysis(analysis)

        # Update with better analysis
        analysis.bpm = 127.5
        analysis.bpm_confidence = 0.95
        analysis.key = "Cm"
        analysis.key_confidence = 0.85
        repository.save_analysis(analysis)

        # Verify update
        retrieved = repository.get_analysis(song.id)

        assert retrieved.bpm == 127.5
        assert retrieved.key == "Cm"
