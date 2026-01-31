# music-analysis Development Guidelines

Auto-generated from feature plans. Last updated: 2025-01-28

## Active Technologies

- **Language**: Python 3.11
- **Discord**: py-cord >= 2.4.0
- **YouTube**: yt-dlp >= 2024.1.0
- **Audio Analysis**: aubio >= 0.4.9
- **Fingerprinting**: pyacoustid + chromaprint
- **Database**: SQLite3 (built-in)
- **Testing**: pytest + pytest-asyncio
- **Target**: Raspberry Pi Zero 2 W (ARM64)

## Project Structure

```text
src/
├── bot/           # Discord bot (py-cord)
├── downloader/    # YouTube download (yt-dlp)
├── analyzer/      # Audio analysis (aubio)
├── organizer/     # BPM folder management
├── models/        # Dataclasses
├── db/            # SQLite repository
├── queue/         # Async job processing
└── main.py

tests/
├── unit/
├── integration/
└── conftest.py

deploy/
├── djbot.service  # systemd service
└── setup.sh       # Pi setup script
```

## Commands

```bash
# Development
cd /path/to/music-analysis
source venv/bin/activate
python -m src.main

# Testing
pytest
pytest tests/unit/
pytest -v --tb=short

# Linting
ruff check src/
ruff format src/

# Install dependencies
pip install -r requirements.txt
```

## Code Style

- Python: Follow PEP 8, use type hints
- Async: Use `async/await` for I/O operations
- Tests: TDD - write tests before implementation
- Docstrings: Required for public functions

## Key Constraints

- **Memory**: 512MB RAM limit - use streaming, avoid loading full files
- **Processing**: Sequential only - one song at a time
- **Storage**: Audio on NAS, metadata in local SQLite

## Recent Changes

- 001-dj-workflow-automation: Initial feature - Discord bot for DJ workflow

<!-- MANUAL ADDITIONS START -->
<!-- Add project-specific notes here that should persist across updates -->
<!-- MANUAL ADDITIONS END -->
