"""Shared pytest fixtures for DJ Bot tests."""

import tempfile
from pathlib import Path
from typing import Generator

import pytest

from src.config import Config


@pytest.fixture
def temp_dir() -> Generator[Path, None, None]:
    """Create a temporary directory for test files."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def test_config(temp_dir: Path) -> Config:
    """Create a test configuration with temporary paths."""
    return Config(
        discord_token="test_token_not_real",
        discord_channel_id=None,
        music_path=temp_dir / "music",
        db_path=temp_dir / "test.db",
        processing_path=temp_dir / "processing",
        bpm_min=60,
        bpm_max=180,
        bpm_bucket_size=5,
        max_retries=1,
        max_song_duration=600,
    )


@pytest.fixture
def test_db_path(temp_dir: Path) -> Path:
    """Return path for test database."""
    return temp_dir / "test.db"


@pytest.fixture
def test_music_path(temp_dir: Path) -> Path:
    """Return path for test music storage."""
    music_path = temp_dir / "music"
    music_path.mkdir(parents=True, exist_ok=True)
    return music_path


@pytest.fixture
def test_processing_path(temp_dir: Path) -> Path:
    """Return path for test processing directory."""
    processing_path = temp_dir / "processing"
    processing_path.mkdir(parents=True, exist_ok=True)
    return processing_path


@pytest.fixture
def sample_song_data() -> dict:
    """Return sample song data for testing."""
    return {
        "title": "Test Song",
        "artist": "Test Artist",
        "duration_sec": 180,
        "youtube_url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        "youtube_id": "dQw4w9WgXcQ",
    }


@pytest.fixture
def sample_analysis_data() -> dict:
    """Return sample audio analysis data for testing."""
    return {
        "bpm": 128.0,
        "bpm_confidence": 0.95,
        "key": "Am",
        "key_confidence": 0.80,
        "intensity": 7,
        "energy_profile": [0.3, 0.5, 0.7, 0.9, 0.8, 0.6],
    }
