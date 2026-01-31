"""Tests for QueueProcessor."""

import asyncio
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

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
    return config


@pytest.fixture
def queue_processor(repository, mock_config):
    """Create queue processor for testing."""
    return QueueProcessor(repository, mock_config)


class TestQueueProcessor:
    """Tests for QueueProcessor."""

    @pytest.mark.asyncio
    async def test_enqueue_job(self, queue_processor: QueueProcessor):
        """Test enqueueing a job."""
        job = DownloadJob(
            query="test song",
            discord_user_id="123",
            discord_channel_id="456",
            status=JobStatus.QUEUED,
        )

        enqueued = await queue_processor.enqueue(job)

        assert enqueued.id is not None
        assert queue_processor.get_queue_size() == 1

    @pytest.mark.asyncio
    async def test_start_stop(self, queue_processor: QueueProcessor):
        """Test starting and stopping processor."""
        await queue_processor.start()
        assert queue_processor._running is True

        await queue_processor.stop()
        assert queue_processor._running is False

    @pytest.mark.asyncio
    async def test_get_current_job(self, queue_processor: QueueProcessor):
        """Test getting current job when none processing."""
        current = queue_processor.get_current_job()
        assert current is None

    @pytest.mark.asyncio
    async def test_status_callback(self, queue_processor: QueueProcessor):
        """Test status update callback is called."""
        callback = AsyncMock()
        queue_processor.on_status_update = callback

        # Create mock download handler that returns video info
        mock_download_handler = MagicMock()
        mock_download_handler.search.return_value = {
            "id": "test123",
            "title": "Test Song",
        }
        mock_download_handler.download.return_value = Song(
            title="Test Song",
            artist="Test Artist",
            duration_sec=180,
            youtube_url="https://www.youtube.com/watch?v=test123",
            youtube_id="test123",
            file_path="/tmp/test.mp3",
            status=SongStatus.DOWNLOADED,
        )

        queue_processor.download_handler = mock_download_handler

        job = DownloadJob(
            query="test song",
            discord_user_id="123",
            discord_channel_id="456",
            status=JobStatus.QUEUED,
        )

        await queue_processor.enqueue(job)
        await queue_processor.start()

        # Give processor time to process
        await asyncio.sleep(0.5)

        await queue_processor.stop()

        # Callback should have been called
        assert callback.called

    @pytest.mark.asyncio
    async def test_load_pending_jobs(self, queue_processor: QueueProcessor, repository):
        """Test loading pending jobs from database on startup."""
        # Create pending job directly in database
        job = DownloadJob(
            query="pending song",
            discord_user_id="123",
            discord_channel_id="456",
            status=JobStatus.QUEUED,
        )
        repository.create_job(job)

        # Start processor - should load pending job
        await queue_processor._load_pending_jobs()

        assert queue_processor.get_queue_size() == 1
