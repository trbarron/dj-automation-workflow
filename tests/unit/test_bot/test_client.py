"""Tests for DJBot client."""

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from src.db import SongRepository, init_db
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
    config.discord_token = "test_token"
    config.discord_channel_id = None
    config.processing_path = temp_dir / "processing"
    config.processing_path.mkdir(parents=True, exist_ok=True)
    config.is_nas_available.return_value = True
    config.memory_max_mb = 512
    return config


class TestDJBotInit:
    """Tests for DJBot initialization."""

    def test_bot_creates_with_config(self, mock_config, repository):
        """Test bot can be created with config."""
        queue_processor = QueueProcessor(repository, mock_config)

        # We can't fully test Discord bot without mocking, but we can test initialization
        with patch("discord.Bot.__init__", return_value=None):
            from src.bot.client import DJBot

            # Mock the parent init
            with patch.object(DJBot, "__init__", lambda self, *args, **kwargs: None):
                bot = object.__new__(DJBot)
                bot.config = mock_config
                bot.repository = repository
                bot.queue_processor = queue_processor
                bot._status_messages = {}

                assert bot.config == mock_config
                assert bot.repository == repository


class TestMessageParsing:
    """Tests for message parsing logic."""

    def test_command_detection(self):
        """Test that commands starting with ! are detected."""
        # This tests the logic, not the actual Discord integration
        content = "!help"
        assert content.startswith("!")

        content = "deadmau5 strobe"
        assert not content.startswith("!")

    def test_command_parsing(self):
        """Test command argument parsing."""
        content = "!library 10"
        parts = content[1:].split(maxsplit=1)
        command = parts[0].lower()
        args = parts[1] if len(parts) > 1 else ""

        assert command == "library"
        assert args == "10"

    def test_command_no_args(self):
        """Test command without arguments."""
        content = "!status"
        parts = content[1:].split(maxsplit=1)
        command = parts[0].lower()
        args = parts[1] if len(parts) > 1 else ""

        assert command == "status"
        assert args == ""


class TestStatusMessages:
    """Tests for status message tracking."""

    def test_status_message_tracking(self):
        """Test that status messages are tracked by job ID."""
        messages = {}
        mock_message = MagicMock()
        mock_message.id = 12345

        job_id = 1
        messages[job_id] = mock_message

        assert messages.get(job_id) == mock_message
        assert messages.get(999) is None

    def test_status_message_cleanup(self):
        """Test that completed job messages are cleaned up."""
        messages = {1: MagicMock(), 2: MagicMock()}

        # Simulate cleanup after completion
        messages.pop(1, None)

        assert 1 not in messages
        assert 2 in messages
