"""Configuration management for DJ Bot."""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv


@dataclass
class Config:
    """Application configuration loaded from environment variables."""

    # Discord settings
    discord_token: str
    discord_channel_id: Optional[int] = None  # Optional: restrict to specific channel

    # Storage paths
    music_path: Path = field(default_factory=lambda: Path("/mnt/music/nas"))
    db_path: Path = field(default_factory=lambda: Path("data/djbot.db"))
    processing_path: Path = field(default_factory=lambda: Path("/mnt/music/nas/processing"))

    # Analysis settings
    bpm_min: int = 60
    bpm_max: int = 180
    bpm_bucket_size: int = 5  # 5 BPM increments for folders

    # Download settings
    max_retries: int = 3
    max_song_duration: int = 3600  # 1 hour max

    # Memory constraints (Pi Zero 2 W)
    memory_warning_mb: int = 400
    memory_max_mb: int = 512

    def __post_init__(self) -> None:
        """Convert string paths to Path objects and validate."""
        if isinstance(self.music_path, str):
            self.music_path = Path(self.music_path)
        if isinstance(self.db_path, str):
            self.db_path = Path(self.db_path)
        if isinstance(self.processing_path, str):
            self.processing_path = Path(self.processing_path)

    def ensure_directories(self) -> None:
        """Create required directories if they don't exist."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.processing_path.mkdir(parents=True, exist_ok=True)

    def is_nas_available(self) -> bool:
        """Check if NAS storage is accessible."""
        return self.music_path.exists() and self.music_path.is_dir()


def load_config() -> Config:
    """Load configuration from environment variables.

    Looks for .env file in current directory or parent directories.
    Required: DISCORD_TOKEN
    Optional: DISCORD_CHANNEL_ID, MUSIC_PATH, DB_PATH, etc.
    """
    load_dotenv()

    discord_token = os.getenv("DISCORD_TOKEN")
    if not discord_token:
        raise ValueError("DISCORD_TOKEN environment variable is required")

    channel_id_str = os.getenv("DISCORD_CHANNEL_ID")
    channel_id = int(channel_id_str) if channel_id_str else None

    return Config(
        discord_token=discord_token,
        discord_channel_id=channel_id,
        music_path=Path(os.getenv("MUSIC_PATH", "/mnt/music/nas")),
        db_path=Path(os.getenv("DB_PATH", "data/djbot.db")),
        processing_path=Path(os.getenv("PROCESSING_PATH", "/mnt/music/nas/processing")),
        bpm_min=int(os.getenv("BPM_MIN", "60")),
        bpm_max=int(os.getenv("BPM_MAX", "180")),
        bpm_bucket_size=int(os.getenv("BPM_BUCKET_SIZE", "5")),
        max_retries=int(os.getenv("MAX_RETRIES", "3")),
        max_song_duration=int(os.getenv("MAX_SONG_DURATION", "3600")),
    )
