# DJ Workflow Automation

> **Retired (December 2026).** This project is no longer developed, and the bot has been removed from the Pi. The code is kept for reference. Don't run the scripts in `deploy/`: they would install the bot on the Pi again.

A Discord bot that automates the DJ music workflow: submit songs from your phone, download from YouTube, analyze audio properties, and organize your library by BPM.

Designed to run on a Raspberry Pi Zero 2 W with music stored on a NAS.

## Features

- **Discord Bot Interface** - Submit song requests from any device
- **YouTube Download** - Automatically downloads audio via yt-dlp
- **Audio Analysis** - Extracts BPM, musical key, energy profile, and audio fingerprint
- **Duplicate Detection** - Uses audio fingerprinting to prevent duplicates
- **BPM Organization** - Automatically organizes songs into BPM-range folders
- **Low Memory** - Streaming processing for 512MB RAM constraint

## Requirements

- Python 3.11+
- Discord bot token
- Network storage (NAS) for music files
- Optional: Raspberry Pi Zero 2 W for headless deployment

## Installation

```bash
# Clone the repository
git clone https://github.com/youruser/music-analysis.git
cd music-analysis

# Create virtual environment
python -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

## Configuration

Create a `.env` file in the project root:

```env
# Required
DISCORD_TOKEN=your_discord_bot_token_here

# Optional
DISCORD_CHANNEL_ID=123456789          # Restrict bot to specific channel
MUSIC_PATH=/mnt/music/nas             # Where to store music files
DB_PATH=data/djbot.db                 # SQLite database location
PROCESSING_PATH=/mnt/music/nas/processing  # Temp processing directory
BPM_MIN=60                            # Minimum BPM for analysis
BPM_MAX=180                           # Maximum BPM for analysis
BPM_BUCKET_SIZE=5                     # BPM folder grouping (e.g., 120-125)
```

## Usage

```bash
# Activate virtual environment
source venv/bin/activate

# Run the bot
python -m src.main
```

### Discord Commands

- `!dl <song>` - Download a song (e.g., `!dl Daft Punk - Around the World`)
- `!status` - Check bot and queue status
- `!library` - Show recent songs in your library
- `!search <query>` - Search your library
- `!bpm <range>` - List songs in BPM range (e.g., `!bpm 125-130`)
- `!help` - Show all available commands

## Development

```bash
# Run tests
pytest

# Run specific test suite
pytest tests/unit/

# Lint code
ruff check src/
ruff format src/
```

## Project Structure

```
src/
├── bot/           # Discord bot (py-cord)
├── downloader/    # YouTube download (yt-dlp)
├── analyzer/      # Audio analysis (aubio)
├── organizer/     # BPM folder management
├── models/        # Data classes
├── db/            # SQLite repository
├── queue/         # Async job processing
├── config.py      # Configuration management
└── main.py        # Entry point

tests/
├── unit/          # Unit tests
├── integration/   # Integration tests
└── conftest.py    # Test fixtures
```

## Deployment (Raspberry Pi)

```bash
# Copy service file
sudo cp deploy/djbot.service /etc/systemd/system/

# Enable and start service
sudo systemctl enable djbot
sudo systemctl start djbot

# View logs
journalctl -u djbot -f