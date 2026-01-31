"""SQLite repository for song and job data."""

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional

from src.models import AudioAnalysis, DownloadJob, JobStatus, Song, SongStatus

# SQL schema from data-model.md
SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS songs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    artist TEXT,
    duration_sec INTEGER NOT NULL,
    youtube_url TEXT NOT NULL UNIQUE,
    youtube_id TEXT NOT NULL UNIQUE,
    file_path TEXT NOT NULL,
    fingerprint TEXT,
    status TEXT NOT NULL DEFAULT 'download_pending'
        CHECK (status IN ('download_pending', 'downloading', 'downloaded',
                          'analyzing', 'ready', 'error')),
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS audio_analysis (
    song_id INTEGER PRIMARY KEY,
    bpm REAL NOT NULL,
    bpm_confidence REAL NOT NULL CHECK (bpm_confidence >= 0 AND bpm_confidence <= 1),
    key TEXT,
    key_confidence REAL CHECK (key_confidence >= 0 AND key_confidence <= 1),
    intensity INTEGER NOT NULL CHECK (intensity >= 1 AND intensity <= 10),
    energy_profile TEXT,
    analyzed_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (song_id) REFERENCES songs(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS download_jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    query TEXT NOT NULL,
    discord_user_id TEXT NOT NULL,
    discord_channel_id TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'queued'
        CHECK (status IN ('queued', 'searching', 'downloading',
                          'analyzing', 'complete', 'failed')),
    error_message TEXT,
    song_id INTEGER,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    completed_at TEXT,
    FOREIGN KEY (song_id) REFERENCES songs(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_songs_status ON songs(status);
CREATE INDEX IF NOT EXISTS idx_songs_youtube_id ON songs(youtube_id);
CREATE INDEX IF NOT EXISTS idx_audio_analysis_bpm ON audio_analysis(bpm);
CREATE INDEX IF NOT EXISTS idx_download_jobs_status ON download_jobs(status);
CREATE INDEX IF NOT EXISTS idx_download_jobs_user ON download_jobs(discord_user_id);
"""


def init_db(db_path: Path) -> sqlite3.Connection:
    """Initialize the database with schema.

    Args:
        db_path: Path to SQLite database file.

    Returns:
        Database connection.
    """
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    conn.commit()
    return conn


class SongRepository:
    """Repository for song and job CRUD operations."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        """Initialize repository with database connection."""
        self.conn = conn

    def create_song(self, song: Song) -> Song:
        """Create a new song record.

        Args:
            song: Song object to create.

        Returns:
            Song with assigned ID.
        """
        cursor = self.conn.execute(
            """
            INSERT INTO songs (title, artist, duration_sec, youtube_url, youtube_id,
                              file_path, fingerprint, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                song.title,
                song.artist,
                song.duration_sec,
                song.youtube_url,
                song.youtube_id,
                song.file_path,
                song.fingerprint,
                song.status.value,
                song.created_at.isoformat(),
                song.updated_at.isoformat(),
            ),
        )
        self.conn.commit()
        song.id = cursor.lastrowid
        return song

    def get_song(self, song_id: int) -> Optional[Song]:
        """Get a song by ID.

        Args:
            song_id: Song ID.

        Returns:
            Song if found, None otherwise.
        """
        row = self.conn.execute(
            "SELECT * FROM songs WHERE id = ?", (song_id,)
        ).fetchone()
        return self._row_to_song(row) if row else None

    def get_song_by_youtube_id(self, youtube_id: str) -> Optional[Song]:
        """Get a song by YouTube video ID.

        Args:
            youtube_id: YouTube video ID (11 chars).

        Returns:
            Song if found, None otherwise.
        """
        row = self.conn.execute(
            "SELECT * FROM songs WHERE youtube_id = ?", (youtube_id,)
        ).fetchone()
        return self._row_to_song(row) if row else None

    def get_song_by_fingerprint(self, fingerprint: str) -> Optional[Song]:
        """Get a song by audio fingerprint.

        Args:
            fingerprint: Chromaprint audio fingerprint.

        Returns:
            Song if found, None otherwise.
        """
        row = self.conn.execute(
            "SELECT * FROM songs WHERE fingerprint = ?", (fingerprint,)
        ).fetchone()
        return self._row_to_song(row) if row else None

    def update_song(self, song: Song) -> Song:
        """Update an existing song record.

        Args:
            song: Song with updated data.

        Returns:
            Updated song.
        """
        song.updated_at = datetime.now()
        self.conn.execute(
            """
            UPDATE songs SET
                title = ?, artist = ?, duration_sec = ?, youtube_url = ?,
                youtube_id = ?, file_path = ?, fingerprint = ?, status = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (
                song.title,
                song.artist,
                song.duration_sec,
                song.youtube_url,
                song.youtube_id,
                song.file_path,
                song.fingerprint,
                song.status.value,
                song.updated_at.isoformat(),
                song.id,
            ),
        )
        self.conn.commit()
        return song

    def get_songs_by_status(self, status: SongStatus) -> list[Song]:
        """Get all songs with a specific status.

        Args:
            status: Song status to filter by.

        Returns:
            List of songs with the given status.
        """
        rows = self.conn.execute(
            "SELECT * FROM songs WHERE status = ? ORDER BY created_at DESC",
            (status.value,),
        ).fetchall()
        return [self._row_to_song(row) for row in rows]

    def get_songs_by_bpm_range(
        self, min_bpm: float, max_bpm: float
    ) -> list[tuple[Song, AudioAnalysis]]:
        """Get songs within a BPM range with their analysis.

        Args:
            min_bpm: Minimum BPM (inclusive).
            max_bpm: Maximum BPM (exclusive).

        Returns:
            List of (Song, AudioAnalysis) tuples.
        """
        rows = self.conn.execute(
            """
            SELECT s.*, a.bpm, a.bpm_confidence, a.key, a.key_confidence,
                   a.intensity, a.energy_profile, a.analyzed_at
            FROM songs s
            JOIN audio_analysis a ON s.id = a.song_id
            WHERE a.bpm >= ? AND a.bpm < ?
            ORDER BY a.bpm, a.key
            """,
            (min_bpm, max_bpm),
        ).fetchall()

        results = []
        for row in rows:
            song = self._row_to_song(row)
            analysis = AudioAnalysis(
                song_id=song.id,
                bpm=row["bpm"],
                bpm_confidence=row["bpm_confidence"],
                key=row["key"],
                key_confidence=row["key_confidence"],
                intensity=row["intensity"],
                energy_profile=(
                    json.loads(row["energy_profile"]) if row["energy_profile"] else None
                ),
                analyzed_at=datetime.fromisoformat(row["analyzed_at"]),
            )
            results.append((song, analysis))
        return results

    def get_recent_songs(self, limit: int = 10) -> list[tuple[Song, Optional[AudioAnalysis]]]:
        """Get most recent songs with their analysis.

        Args:
            limit: Maximum number of songs to return.

        Returns:
            List of (Song, AudioAnalysis or None) tuples.
        """
        rows = self.conn.execute(
            """
            SELECT s.*, a.bpm, a.bpm_confidence, a.key, a.key_confidence,
                   a.intensity, a.energy_profile, a.analyzed_at
            FROM songs s
            LEFT JOIN audio_analysis a ON s.id = a.song_id
            WHERE s.status = 'ready'
            ORDER BY s.created_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

        results = []
        for row in rows:
            song = self._row_to_song(row)
            analysis = None
            if row["bpm"] is not None:
                analysis = AudioAnalysis(
                    song_id=song.id,
                    bpm=row["bpm"],
                    bpm_confidence=row["bpm_confidence"],
                    key=row["key"],
                    key_confidence=row["key_confidence"],
                    intensity=row["intensity"],
                    energy_profile=(
                        json.loads(row["energy_profile"]) if row["energy_profile"] else None
                    ),
                    analyzed_at=datetime.fromisoformat(row["analyzed_at"]),
                )
            results.append((song, analysis))
        return results

    def save_analysis(self, analysis: AudioAnalysis) -> AudioAnalysis:
        """Save or update audio analysis for a song.

        Args:
            analysis: AudioAnalysis to save.

        Returns:
            Saved analysis.
        """
        energy_json = json.dumps(analysis.energy_profile) if analysis.energy_profile else None

        self.conn.execute(
            """
            INSERT OR REPLACE INTO audio_analysis
            (song_id, bpm, bpm_confidence, key, key_confidence, intensity,
             energy_profile, analyzed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                analysis.song_id,
                analysis.bpm,
                analysis.bpm_confidence,
                analysis.key,
                analysis.key_confidence,
                analysis.intensity,
                energy_json,
                analysis.analyzed_at.isoformat(),
            ),
        )
        self.conn.commit()
        return analysis

    def get_analysis(self, song_id: int) -> Optional[AudioAnalysis]:
        """Get audio analysis for a song.

        Args:
            song_id: Song ID.

        Returns:
            AudioAnalysis if found, None otherwise.
        """
        row = self.conn.execute(
            "SELECT * FROM audio_analysis WHERE song_id = ?", (song_id,)
        ).fetchone()

        if not row:
            return None

        return AudioAnalysis(
            song_id=row["song_id"],
            bpm=row["bpm"],
            bpm_confidence=row["bpm_confidence"],
            key=row["key"],
            key_confidence=row["key_confidence"],
            intensity=row["intensity"],
            energy_profile=json.loads(row["energy_profile"]) if row["energy_profile"] else None,
            analyzed_at=datetime.fromisoformat(row["analyzed_at"]),
        )

    # Download Job methods

    def create_job(self, job: DownloadJob) -> DownloadJob:
        """Create a new download job.

        Args:
            job: DownloadJob to create.

        Returns:
            Job with assigned ID.
        """
        cursor = self.conn.execute(
            """
            INSERT INTO download_jobs (query, discord_user_id, discord_channel_id,
                                       status, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                job.query,
                job.discord_user_id,
                job.discord_channel_id,
                job.status.value,
                job.created_at.isoformat(),
            ),
        )
        self.conn.commit()
        job.id = cursor.lastrowid
        return job

    def update_job(self, job: DownloadJob) -> DownloadJob:
        """Update an existing download job.

        Args:
            job: Job with updated data.

        Returns:
            Updated job.
        """
        self.conn.execute(
            """
            UPDATE download_jobs SET
                status = ?, error_message = ?, song_id = ?, completed_at = ?
            WHERE id = ?
            """,
            (
                job.status.value,
                job.error_message,
                job.song_id,
                job.completed_at.isoformat() if job.completed_at else None,
                job.id,
            ),
        )
        self.conn.commit()
        return job

    def get_pending_jobs(self) -> list[DownloadJob]:
        """Get all queued jobs waiting to be processed.

        Returns:
            List of jobs with QUEUED status.
        """
        rows = self.conn.execute(
            """
            SELECT * FROM download_jobs
            WHERE status = 'queued'
            ORDER BY created_at ASC
            """,
        ).fetchall()
        return [self._row_to_job(row) for row in rows]

    def get_total_songs(self) -> int:
        """Get total count of ready songs in library."""
        row = self.conn.execute(
            "SELECT COUNT(*) as count FROM songs WHERE status = 'ready'"
        ).fetchone()
        return row["count"] if row else 0

    def search_songs(self, query: str, limit: int = 10) -> list[tuple[Song, Optional[AudioAnalysis]]]:
        """Search songs by title or artist.

        Args:
            query: Search string.
            limit: Maximum results.

        Returns:
            List of matching (Song, AudioAnalysis or None) tuples.
        """
        search_pattern = f"%{query}%"
        rows = self.conn.execute(
            """
            SELECT s.*, a.bpm, a.bpm_confidence, a.key, a.key_confidence,
                   a.intensity, a.energy_profile, a.analyzed_at
            FROM songs s
            LEFT JOIN audio_analysis a ON s.id = a.song_id
            WHERE s.status = 'ready'
              AND (s.title LIKE ? OR s.artist LIKE ? OR CAST(a.bpm AS TEXT) LIKE ?)
            ORDER BY s.title
            LIMIT ?
            """,
            (search_pattern, search_pattern, search_pattern, limit),
        ).fetchall()

        results = []
        for row in rows:
            song = self._row_to_song(row)
            analysis = None
            if row["bpm"] is not None:
                analysis = AudioAnalysis(
                    song_id=song.id,
                    bpm=row["bpm"],
                    bpm_confidence=row["bpm_confidence"],
                    key=row["key"],
                    key_confidence=row["key_confidence"],
                    intensity=row["intensity"],
                    energy_profile=(
                        json.loads(row["energy_profile"]) if row["energy_profile"] else None
                    ),
                    analyzed_at=datetime.fromisoformat(row["analyzed_at"]),
                )
            results.append((song, analysis))
        return results

    def _row_to_song(self, row: sqlite3.Row) -> Song:
        """Convert database row to Song object."""
        return Song(
            id=row["id"],
            title=row["title"],
            artist=row["artist"],
            duration_sec=row["duration_sec"],
            youtube_url=row["youtube_url"],
            youtube_id=row["youtube_id"],
            file_path=row["file_path"],
            fingerprint=row["fingerprint"],
            status=SongStatus(row["status"]),
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
        )

    def _row_to_job(self, row: sqlite3.Row) -> DownloadJob:
        """Convert database row to DownloadJob object."""
        return DownloadJob(
            id=row["id"],
            query=row["query"],
            discord_user_id=row["discord_user_id"],
            discord_channel_id=row["discord_channel_id"],
            status=JobStatus(row["status"]),
            error_message=row["error_message"],
            song_id=row["song_id"],
            created_at=datetime.fromisoformat(row["created_at"]),
            completed_at=(
                datetime.fromisoformat(row["completed_at"]) if row["completed_at"] else None
            ),
        )
