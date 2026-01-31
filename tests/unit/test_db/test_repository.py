"""Tests for SongRepository CRUD operations."""

from pathlib import Path

import pytest

from src.db import SongRepository, init_db
from src.models import AudioAnalysis, DownloadJob, JobStatus, Song, SongStatus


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


class TestSongCRUD:
    """Tests for Song CRUD operations."""

    def test_create_song(self, repository: SongRepository, sample_song_data: dict):
        """Test creating a new song."""
        song = Song(
            **sample_song_data,
            file_path="/mnt/music/processing/test.mp3",
            status=SongStatus.DOWNLOAD_PENDING,
        )

        created = repository.create_song(song)

        assert created.id is not None
        assert created.title == sample_song_data["title"]
        assert created.youtube_id == sample_song_data["youtube_id"]

    def test_get_song(self, repository: SongRepository, sample_song_data: dict):
        """Test retrieving a song by ID."""
        song = Song(
            **sample_song_data,
            file_path="/mnt/music/processing/test.mp3",
            status=SongStatus.READY,
        )
        created = repository.create_song(song)

        retrieved = repository.get_song(created.id)

        assert retrieved is not None
        assert retrieved.id == created.id
        assert retrieved.title == song.title

    def test_get_song_not_found(self, repository: SongRepository):
        """Test retrieving non-existent song returns None."""
        result = repository.get_song(999)
        assert result is None

    def test_get_song_by_youtube_id(self, repository: SongRepository, sample_song_data: dict):
        """Test retrieving a song by YouTube ID."""
        song = Song(
            **sample_song_data,
            file_path="/mnt/music/processing/test.mp3",
            status=SongStatus.READY,
        )
        repository.create_song(song)

        retrieved = repository.get_song_by_youtube_id(sample_song_data["youtube_id"])

        assert retrieved is not None
        assert retrieved.youtube_id == sample_song_data["youtube_id"]

    def test_update_song(self, repository: SongRepository, sample_song_data: dict):
        """Test updating a song."""
        song = Song(
            **sample_song_data,
            file_path="/mnt/music/processing/test.mp3",
            status=SongStatus.DOWNLOADING,
        )
        created = repository.create_song(song)

        created.status = SongStatus.READY
        created.file_path = "/mnt/music/125-130/test.mp3"
        updated = repository.update_song(created)

        assert updated.status == SongStatus.READY
        assert updated.file_path == "/mnt/music/125-130/test.mp3"

    def test_get_songs_by_status(self, repository: SongRepository, sample_song_data: dict):
        """Test filtering songs by status."""
        # Create songs with different statuses
        song1 = Song(
            **sample_song_data,
            file_path="/mnt/music/processing/test1.mp3",
            status=SongStatus.READY,
        )
        song1.youtube_id = "test1234567"
        song1.youtube_url = "https://www.youtube.com/watch?v=test1234567"

        song2 = Song(
            title="Song 2",
            artist="Artist 2",
            duration_sec=200,
            youtube_url="https://www.youtube.com/watch?v=test2345678",
            youtube_id="test2345678",
            file_path="/mnt/music/processing/test2.mp3",
            status=SongStatus.DOWNLOADING,
        )

        repository.create_song(song1)
        repository.create_song(song2)

        ready_songs = repository.get_songs_by_status(SongStatus.READY)

        assert len(ready_songs) == 1
        assert ready_songs[0].status == SongStatus.READY


class TestAudioAnalysis:
    """Tests for AudioAnalysis operations."""

    def test_save_analysis(self, repository: SongRepository, sample_song_data: dict):
        """Test saving audio analysis."""
        song = Song(
            **sample_song_data,
            file_path="/mnt/music/125-130/test.mp3",
            status=SongStatus.READY,
        )
        created = repository.create_song(song)

        analysis = AudioAnalysis(
            song_id=created.id,
            bpm=128.0,
            bpm_confidence=0.95,
            key="Am",
            key_confidence=0.80,
            intensity=7,
            energy_profile=[0.3, 0.5, 0.7, 0.9],
        )

        saved = repository.save_analysis(analysis)

        assert saved.bpm == 128.0
        assert saved.key == "Am"

    def test_get_analysis(self, repository: SongRepository, sample_song_data: dict):
        """Test retrieving audio analysis."""
        song = Song(
            **sample_song_data,
            file_path="/mnt/music/125-130/test.mp3",
            status=SongStatus.READY,
        )
        created = repository.create_song(song)

        analysis = AudioAnalysis(
            song_id=created.id,
            bpm=128.0,
            bpm_confidence=0.95,
            key="Am",
            key_confidence=0.80,
            intensity=7,
        )
        repository.save_analysis(analysis)

        retrieved = repository.get_analysis(created.id)

        assert retrieved is not None
        assert retrieved.bpm == 128.0
        assert retrieved.key == "Am"

    def test_get_songs_by_bpm_range(self, repository: SongRepository):
        """Test filtering songs by BPM range."""
        # Create song with analysis
        song = Song(
            title="House Track",
            artist="DJ Test",
            duration_sec=300,
            youtube_url="https://www.youtube.com/watch?v=bpmtest1234",
            youtube_id="bpmtest1234",
            file_path="/mnt/music/125-130/house.mp3",
            status=SongStatus.READY,
        )
        created = repository.create_song(song)

        analysis = AudioAnalysis(
            song_id=created.id,
            bpm=128.0,
            bpm_confidence=0.95,
            key="Am",
            key_confidence=0.80,
            intensity=7,
        )
        repository.save_analysis(analysis)

        results = repository.get_songs_by_bpm_range(125, 130)

        assert len(results) == 1
        song, analysis = results[0]
        assert 125 <= analysis.bpm < 130


class TestDownloadJob:
    """Tests for DownloadJob operations."""

    def test_create_job(self, repository: SongRepository):
        """Test creating a download job."""
        job = DownloadJob(
            query="deadmau5 strobe",
            discord_user_id="123456789",
            discord_channel_id="987654321",
            status=JobStatus.QUEUED,
        )

        created = repository.create_job(job)

        assert created.id is not None
        assert created.query == "deadmau5 strobe"
        assert created.status == JobStatus.QUEUED

    def test_update_job(self, repository: SongRepository):
        """Test updating a download job."""
        job = DownloadJob(
            query="test query",
            discord_user_id="123456789",
            discord_channel_id="987654321",
            status=JobStatus.QUEUED,
        )
        created = repository.create_job(job)

        created.status = JobStatus.DOWNLOADING
        updated = repository.update_job(created)

        assert updated.status == JobStatus.DOWNLOADING

    def test_get_pending_jobs(self, repository: SongRepository):
        """Test retrieving pending jobs."""
        job1 = DownloadJob(
            query="song 1",
            discord_user_id="123",
            discord_channel_id="456",
            status=JobStatus.QUEUED,
        )
        job2 = DownloadJob(
            query="song 2",
            discord_user_id="123",
            discord_channel_id="456",
            status=JobStatus.COMPLETE,
        )

        repository.create_job(job1)
        repository.create_job(job2)

        pending = repository.get_pending_jobs()

        assert len(pending) == 1
        assert pending[0].query == "song 1"


class TestSearch:
    """Tests for search functionality."""

    def test_search_songs(self, repository: SongRepository):
        """Test searching songs by title."""
        song = Song(
            title="Deadmau5 - Strobe",
            artist="Deadmau5",
            duration_sec=600,
            youtube_url="https://www.youtube.com/watch?v=searchtest1",
            youtube_id="searchtest1",
            file_path="/mnt/music/125-130/strobe.mp3",
            status=SongStatus.READY,
        )
        created = repository.create_song(song)

        analysis = AudioAnalysis(
            song_id=created.id,
            bpm=128.0,
            bpm_confidence=0.95,
            key="Am",
            key_confidence=0.80,
            intensity=7,
        )
        repository.save_analysis(analysis)

        results = repository.search_songs("strobe")

        assert len(results) == 1
        assert "Strobe" in results[0][0].title

    def test_get_total_songs(self, repository: SongRepository):
        """Test counting total songs."""
        song = Song(
            title="Test",
            artist="Test",
            duration_sec=180,
            youtube_url="https://www.youtube.com/watch?v=counttest1",
            youtube_id="counttest1",
            file_path="/mnt/music/test.mp3",
            status=SongStatus.READY,
        )
        repository.create_song(song)

        total = repository.get_total_songs()

        assert total == 1
