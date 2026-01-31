"""Integration tests for download workflow."""

import asyncio
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.db import SongRepository, init_db
from src.models import DownloadJob, JobStatus, Song, SongStatus
from src.queue import QueueProcessor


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


@pytest.fixture
def mock_config(temp_dir: Path):
    """Create mock config."""
    config = MagicMock()
    config.processing_path = temp_dir / "processing"
    config.processing_path.mkdir(parents=True, exist_ok=True)
    config.music_path = temp_dir / "music"
    config.music_path.mkdir(parents=True, exist_ok=True)
    config.max_retries = 3
    config.max_song_duration = 3600
    return config


class TestDownloadWorkflow:
    """Integration tests for the complete download workflow."""

    @pytest.mark.asyncio
    async def test_full_download_workflow(self, repository, mock_config, temp_dir):
        """Test complete workflow: queue → search → download → save."""
        queue_processor = QueueProcessor(repository, mock_config)

        # Create mock download handler
        mock_downloader = MagicMock()
        mock_downloader.search.return_value = {
            "id": "test123",
            "title": "Test Artist - Test Song",
            "duration": 180,
            "webpage_url": "https://www.youtube.com/watch?v=test123",
        }

        # Create a mock downloaded file
        test_file = temp_dir / "processing" / "test.mp3"
        test_file.parent.mkdir(parents=True, exist_ok=True)
        test_file.touch()

        mock_downloader.download.return_value = Song(
            title="Test Song",
            artist="Test Artist",
            duration_sec=180,
            youtube_url="https://www.youtube.com/watch?v=test123",
            youtube_id="test123",
            file_path=str(test_file),
            status=SongStatus.DOWNLOADED,
        )

        queue_processor.download_handler = mock_downloader

        # Track status updates
        status_updates = []

        async def track_status(job, message):
            status_updates.append((job.id, message))

        queue_processor.on_status_update = track_status

        # Create and enqueue job
        job = DownloadJob(
            query="test artist test song",
            discord_user_id="123",
            discord_channel_id="456",
            status=JobStatus.QUEUED,
        )

        job = await queue_processor.enqueue(job)
        assert job.id is not None

        # Start processor and wait for processing
        await queue_processor.start()
        await asyncio.sleep(1)  # Give time to process
        await queue_processor.stop()

        # Verify job completed
        # Check that search was called (may be called more than once due to queue timing)
        mock_downloader.search.assert_called_with("test artist test song")

        # Check that download was called at least once
        assert mock_downloader.download.called

        # Check status updates were sent
        assert len(status_updates) > 0

    @pytest.mark.asyncio
    async def test_duplicate_detection_workflow(self, repository, mock_config, temp_dir):
        """Test that duplicates are detected and skipped."""
        queue_processor = QueueProcessor(repository, mock_config)

        # Pre-create a song in the database
        existing_song = Song(
            title="Existing Song",
            artist="Test Artist",
            duration_sec=180,
            youtube_url="https://www.youtube.com/watch?v=existing1",
            youtube_id="existing1",
            file_path="/mnt/music/test.mp3",
            status=SongStatus.READY,
        )
        existing_song = repository.create_song(existing_song)

        # Mock downloader to return same YouTube ID
        mock_downloader = MagicMock()
        mock_downloader.search.return_value = {
            "id": "existing1",  # Same as existing song
            "title": "Existing Song",
            "duration": 180,
            "webpage_url": "https://www.youtube.com/watch?v=existing1",
        }

        queue_processor.download_handler = mock_downloader

        # Track status updates
        status_updates = []

        async def track_status(job, message):
            status_updates.append(message)

        queue_processor.on_status_update = track_status

        # Create job for duplicate
        job = DownloadJob(
            query="existing song",
            discord_user_id="123",
            discord_channel_id="456",
            status=JobStatus.QUEUED,
        )

        await queue_processor.enqueue(job)
        await queue_processor.start()
        await asyncio.sleep(0.5)
        await queue_processor.stop()

        # Download should NOT have been called
        mock_downloader.download.assert_not_called()

        # Should have "already in library" message
        assert any("Already in library" in msg or "already" in msg.lower() for msg in status_updates)

    @pytest.mark.asyncio
    async def test_search_failure_workflow(self, repository, mock_config):
        """Test workflow when search fails."""
        queue_processor = QueueProcessor(repository, mock_config)

        # Mock downloader that returns no results
        mock_downloader = MagicMock()
        mock_downloader.search.return_value = None

        queue_processor.download_handler = mock_downloader

        # Track status
        final_status = []

        async def track_status(job, message):
            final_status.append(message)

        queue_processor.on_status_update = track_status

        job = DownloadJob(
            query="nonexistent song xyz",
            discord_user_id="123",
            discord_channel_id="456",
            status=JobStatus.QUEUED,
        )

        await queue_processor.enqueue(job)
        await queue_processor.start()
        await asyncio.sleep(0.5)
        await queue_processor.stop()

        # Should have error message
        assert any("Could not find" in msg or "❌" in msg for msg in final_status)
