# Data Model: DJ Workflow Automation

**Date**: 2025-01-28
**Branch**: `001-dj-workflow-automation`

## Overview

This document defines the data entities, their relationships, and the SQLite schema for the DJ workflow automation system.

---

## Entity Relationship Diagram

```
┌─────────────────┐       ┌─────────────────────┐
│      Song       │───────│    AudioAnalysis    │
│                 │  1:1  │                     │
├─────────────────┤       ├─────────────────────┤
│ id (PK)         │       │ song_id (PK, FK)    │
│ title           │       │ bpm                 │
│ artist          │       │ bpm_confidence      │
│ duration_sec    │       │ key                 │
│ youtube_url     │       │ key_confidence      │
│ youtube_id      │       │ intensity           │
│ file_path       │       │ energy_profile      │
│ fingerprint     │       │ analyzed_at         │
│ status          │       └─────────────────────┘
│ created_at      │
│ updated_at      │       ┌─────────────────────┐
└─────────────────┘       │    DownloadJob      │
                          ├─────────────────────┤
                          │ id (PK)             │
                          │ query               │
                          │ discord_user_id     │
                          │ discord_channel_id  │
                          │ status              │
                          │ error_message       │
                          │ song_id (FK)        │
                          │ created_at          │
                          │ completed_at        │
                          └─────────────────────┘
```

---

## Entities

### Song

Represents a music track in the library.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | INTEGER | PRIMARY KEY | Auto-increment ID |
| title | TEXT | NOT NULL | Song title (from YouTube) |
| artist | TEXT | NULLABLE | Artist name (parsed from title) |
| duration_sec | INTEGER | NOT NULL | Duration in seconds |
| youtube_url | TEXT | NOT NULL, UNIQUE | Full YouTube URL |
| youtube_id | TEXT | NOT NULL, UNIQUE | YouTube video ID (11 chars) |
| file_path | TEXT | NOT NULL | Path to MP3 on NAS |
| fingerprint | TEXT | NULLABLE | Chromaprint audio fingerprint |
| status | TEXT | NOT NULL | download_pending, downloading, downloaded, analyzing, ready, error |
| created_at | TEXT | NOT NULL | ISO 8601 timestamp |
| updated_at | TEXT | NOT NULL | ISO 8601 timestamp |

**Status State Machine**:
```
download_pending → downloading → downloaded → analyzing → ready
                         ↓              ↓           ↓
                       error          error       error
```

### AudioAnalysis

Musical analysis results for a song. Created after successful analysis.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| song_id | INTEGER | PRIMARY KEY, FK(Song.id) | One-to-one with Song |
| bpm | REAL | NOT NULL | Beats per minute (60-180 normalized) |
| bpm_confidence | REAL | NOT NULL | Confidence score 0.0-1.0 |
| key | TEXT | NULLABLE | Musical key (e.g., "Am", "C", "F#m") |
| key_confidence | REAL | NULLABLE | Confidence score 0.0-1.0 |
| intensity | INTEGER | NOT NULL | Energy rating 1-10 |
| energy_profile | TEXT | NULLABLE | JSON array of energy values over time |
| analyzed_at | TEXT | NOT NULL | ISO 8601 timestamp |

**Key Format**: Standard notation with uppercase root + optional sharp/flat + optional "m" for minor.
Examples: `C`, `Am`, `F#`, `Bbm`

### DownloadJob

Tracks download/analysis requests from Discord.

| Field | Type | Constraints | Description |
|-------|------|-------------|-------------|
| id | INTEGER | PRIMARY KEY | Auto-increment ID |
| query | TEXT | NOT NULL | Original search query from user |
| discord_user_id | TEXT | NOT NULL | Discord user snowflake ID |
| discord_channel_id | TEXT | NOT NULL | Discord channel snowflake ID |
| status | TEXT | NOT NULL | queued, searching, downloading, analyzing, complete, failed |
| error_message | TEXT | NULLABLE | Error details if failed |
| song_id | INTEGER | FK(Song.id), NULLABLE | Linked song after download |
| created_at | TEXT | NOT NULL | ISO 8601 timestamp |
| completed_at | TEXT | NULLABLE | ISO 8601 timestamp |

**Status Flow**:
```
queued → searching → downloading → analyzing → complete
                ↓          ↓           ↓
              failed     failed      failed
```

---

## SQLite Schema

```sql
-- Enable foreign keys
PRAGMA foreign_keys = ON;

-- Songs table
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

-- Audio analysis table (one-to-one with songs)
CREATE TABLE IF NOT EXISTS audio_analysis (
    song_id INTEGER PRIMARY KEY,
    bpm REAL NOT NULL,
    bpm_confidence REAL NOT NULL CHECK (bpm_confidence >= 0 AND bpm_confidence <= 1),
    key TEXT,
    key_confidence REAL CHECK (key_confidence >= 0 AND key_confidence <= 1),
    intensity INTEGER NOT NULL CHECK (intensity >= 1 AND intensity <= 10),
    energy_profile TEXT,  -- JSON array
    analyzed_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (song_id) REFERENCES songs(id) ON DELETE CASCADE
);

-- Download jobs table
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

-- Indexes for common queries
CREATE INDEX IF NOT EXISTS idx_songs_status ON songs(status);
CREATE INDEX IF NOT EXISTS idx_songs_youtube_id ON songs(youtube_id);
CREATE INDEX IF NOT EXISTS idx_audio_analysis_bpm ON audio_analysis(bpm);
CREATE INDEX IF NOT EXISTS idx_download_jobs_status ON download_jobs(status);
CREATE INDEX IF NOT EXISTS idx_download_jobs_user ON download_jobs(discord_user_id);

-- Trigger to update updated_at on songs
CREATE TRIGGER IF NOT EXISTS update_songs_timestamp
AFTER UPDATE ON songs
BEGIN
    UPDATE songs SET updated_at = datetime('now') WHERE id = NEW.id;
END;
```

---

## Python Dataclasses

```python
from dataclasses import dataclass
from datetime import datetime
from typing import Optional
from enum import Enum

class SongStatus(Enum):
    DOWNLOAD_PENDING = "download_pending"
    DOWNLOADING = "downloading"
    DOWNLOADED = "downloaded"
    ANALYZING = "analyzing"
    READY = "ready"
    ERROR = "error"

class JobStatus(Enum):
    QUEUED = "queued"
    SEARCHING = "searching"
    DOWNLOADING = "downloading"
    ANALYZING = "analyzing"
    COMPLETE = "complete"
    FAILED = "failed"

@dataclass
class Song:
    id: Optional[int]
    title: str
    artist: Optional[str]
    duration_sec: int
    youtube_url: str
    youtube_id: str
    file_path: str
    fingerprint: Optional[str]
    status: SongStatus
    created_at: datetime
    updated_at: datetime

@dataclass
class AudioAnalysis:
    song_id: int
    bpm: float
    bpm_confidence: float
    key: Optional[str]
    key_confidence: Optional[float]
    intensity: int  # 1-10
    energy_profile: Optional[list[float]]
    analyzed_at: datetime

@dataclass
class DownloadJob:
    id: Optional[int]
    query: str
    discord_user_id: str
    discord_channel_id: str
    status: JobStatus
    error_message: Optional[str]
    song_id: Optional[int]
    created_at: datetime
    completed_at: Optional[datetime]
```

---

## Validation Rules

### Song
- `title`: Non-empty string, max 500 chars
- `youtube_id`: Exactly 11 characters (YouTube standard)
- `youtube_url`: Must start with `https://www.youtube.com/` or `https://youtu.be/`
- `duration_sec`: Positive integer, max 3600 (1 hour limit)
- `file_path`: Must be valid path under configured NAS mount

### AudioAnalysis
- `bpm`: Range 60-180 (normalized from detection)
- `bpm_confidence`: Range 0.0-1.0
- `key`: Must match pattern `^[A-G][#b]?m?$`
- `intensity`: Integer 1-10

### DownloadJob
- `query`: Non-empty string, max 200 chars
- `discord_user_id`: Valid Discord snowflake (numeric string)
- `discord_channel_id`: Valid Discord snowflake (numeric string)

---

## BPM Folder Organization

Songs are organized into folders based on BPM ranges (5 BPM increments):

```
/mnt/music/
├── 100-105/
├── 105-110/
├── 110-115/
├── 115-120/
├── 120-125/    # Common house/techno range
├── 125-130/
├── 130-135/
├── 135-140/
├── 140-145/
├── 145-150/
├── other/      # Variable BPM or analysis failed
└── processing/ # Temporary during download/analysis
```

File naming: `{artist} - {title}.mp3` (sanitized for filesystem)
