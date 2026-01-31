"""Song and audio analysis data models."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class SongStatus(Enum):
    """Status of a song in the library."""

    DOWNLOAD_PENDING = "download_pending"
    DOWNLOADING = "downloading"
    DOWNLOADED = "downloaded"
    ANALYZING = "analyzing"
    READY = "ready"
    ERROR = "error"


class JobStatus(Enum):
    """Status of a download job."""

    QUEUED = "queued"
    SEARCHING = "searching"
    DOWNLOADING = "downloading"
    ANALYZING = "analyzing"
    COMPLETE = "complete"
    FAILED = "failed"


@dataclass
class Song:
    """A music track in the library."""

    title: str
    artist: Optional[str]
    duration_sec: int
    youtube_url: str
    youtube_id: str
    file_path: str
    status: SongStatus
    id: Optional[int] = None
    fingerprint: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)

    def __post_init__(self) -> None:
        """Convert string status to enum if needed."""
        if isinstance(self.status, str):
            self.status = SongStatus(self.status)


@dataclass
class AudioAnalysis:
    """Musical analysis results for a song."""

    song_id: int
    bpm: float
    bpm_confidence: float
    intensity: int  # 1-10
    key: Optional[str] = None
    key_confidence: Optional[float] = None
    energy_profile: Optional[list[float]] = None
    analyzed_at: datetime = field(default_factory=datetime.now)

    def __post_init__(self) -> None:
        """Validate analysis data."""
        if not 60 <= self.bpm <= 180:
            # Normalize BPM to valid range (handle half/double detection)
            if self.bpm < 60:
                self.bpm = self.bpm * 2
            elif self.bpm > 180:
                self.bpm = self.bpm / 2

        if not 1 <= self.intensity <= 10:
            self.intensity = max(1, min(10, self.intensity))


@dataclass
class DownloadJob:
    """Tracks a download/analysis request from Discord."""

    query: str
    discord_user_id: str
    discord_channel_id: str
    status: JobStatus
    id: Optional[int] = None
    error_message: Optional[str] = None
    song_id: Optional[int] = None
    created_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None

    def __post_init__(self) -> None:
        """Convert string status to enum if needed."""
        if isinstance(self.status, str):
            self.status = JobStatus(self.status)

    def mark_complete(self, song_id: int) -> None:
        """Mark job as successfully completed."""
        self.status = JobStatus.COMPLETE
        self.song_id = song_id
        self.completed_at = datetime.now()

    def mark_failed(self, error: str) -> None:
        """Mark job as failed with error message."""
        self.status = JobStatus.FAILED
        self.error_message = error
        self.completed_at = datetime.now()
