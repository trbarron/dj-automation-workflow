# Implementation Plan: DJ Workflow Automation

**Branch**: `001-dj-workflow-automation` | **Date**: 2025-01-28 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/001-dj-workflow-automation/spec.md`

## Summary

A Discord bot running on Raspberry Pi Zero 2 W that automates the DJ workflow: accept song requests via Discord messages, download audio from YouTube, analyze musical properties (BPM, key, energy), organize into BPM-based folders on network storage, and suggest optimal set ordering for mixing.

**Key Architecture Decision**: P1-P3 (download, basic analysis, organization) run on Pi Zero. P4-P5 (advanced suggestions, structure detection) can be offloaded to more powerful hardware if needed.

## Technical Context

**Language/Version**: Python 3.14
**Primary Dependencies**:
- py-cord >= 2.4.0 (Discord bot - better maintained than discord.py)
- yt-dlp >= 2024.1.0 (YouTube download)
- aubio >= 0.4.9 (BPM detection - lightweight, ARM-friendly)
- pyacoustid >= 1.3.0 (audio fingerprinting for duplicates)
- SQLite3 (built-in)

**Storage**: SQLite for metadata, NAS mount (autofs) for audio files (MP3 320kbps)
**Testing**: pytest with pytest-asyncio for async Discord bot testing
**Target Platform**: Raspberry Pi Zero 2 W (ARM64, Raspberry Pi OS Lite)
**Project Type**: Single project (headless service)
**Performance Goals**: Process 1 song every 15 minutes, Discord response <2s
**Constraints**: 512MB RAM (ZRAM enabled), sequential processing, network storage
**Scale/Scope**: Single user, ~500-1000 songs library, personal use

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

### I. Quality First
- [x] **TDD**: Tests written before implementation - pytest test files created first
- [x] **Code Review**: All changes reviewed before merge
- [x] **Documentation**: Public APIs documented with docstrings

### II. Modular Architecture
- [x] **Single Responsibility**: Separate modules for bot, downloader, analyzer, organizer
- [x] **Explicit Dependencies**: Dependency injection for services (database, file storage)
- [x] **Clean Interfaces**: Each module exposes clear interface, hides implementation

### III. Simplicity
- [x] **YAGNI**: MVP focuses on P1-P3 user stories only; P4-P5 deferred
- [x] **Minimal Dependencies**: Only essential libraries (py-cord, yt-dlp, aubio, sqlite3)
- [x] **Readable Over Clever**: Straightforward Python, no premature optimization

**Gate Status**: ✅ PASS - Design aligns with all three principles

## Project Structure

### Documentation (this feature)

```text
specs/001-dj-workflow-automation/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output (Discord command interface)
└── tasks.md             # Phase 2 output (/speckit.tasks command)
```

### Source Code (repository root)

```text
src/
├── bot/                 # Discord bot module
│   ├── __init__.py
│   ├── client.py        # Bot client and event handlers
│   └── commands.py      # Discord command definitions
├── downloader/          # YouTube download module
│   ├── __init__.py
│   └── youtube.py       # yt-dlp wrapper
├── analyzer/            # Audio analysis module
│   ├── __init__.py
│   ├── bpm.py           # BPM detection (aubio)
│   ├── key.py           # Key detection
│   └── fingerprint.py   # Audio fingerprinting (chromaprint)
├── organizer/           # Library organization module
│   ├── __init__.py
│   └── folders.py       # BPM folder management
├── models/              # Data models
│   ├── __init__.py
│   └── song.py          # Song, AudioAnalysis dataclasses
├── db/                  # Database layer
│   ├── __init__.py
│   └── repository.py    # Song repository (CRUD)
├── queue/               # Job queue for async processing
│   ├── __init__.py
│   └── processor.py     # Download/analysis queue
├── config.py            # Configuration management
└── main.py              # Application entry point

tests/
├── unit/
│   ├── test_analyzer/
│   ├── test_downloader/
│   └── test_organizer/
├── integration/
│   └── test_workflow.py
└── conftest.py

deploy/
├── djbot.service        # systemd service file
└── setup.sh             # Pi Zero setup script
```

**Structure Decision**: Single project structure. Discord is the UI. Modular design: bot → queue → downloader → analyzer → organizer. Each module independently testable with dependency injection.

## Complexity Tracking

No constitution violations requiring justification. Design follows all three principles.

## Hardware Split (P4/P5 Offloading)

For P4 (set suggestions) and P5 (structure detection), these features can be:
1. **Deferred**: Implemented later when basic flow works
2. **Offloaded**: Run on a more powerful machine (desktop, NAS, or cloud)
3. **Simplified**: Use simpler algorithms that work on Pi Zero

The current plan focuses on P1-P3 running entirely on Pi Zero 2 W.
