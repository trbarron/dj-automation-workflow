# Research: DJ Workflow Automation

**Date**: 2025-01-28
**Branch**: `001-dj-workflow-automation`

## Executive Summary

This document captures technology decisions for the DJ workflow automation bot running on Raspberry Pi Zero 2 W. Key constraint: 512MB RAM requires lightweight libraries and streaming audio processing.

---

## 1. Discord Bot Library

### Decision: py-cord >= 2.4.0

### Rationale
- 100% discord.py compatible API (easy migration)
- Actively maintained (weekly releases)
- Built-in slash commands, buttons, dropdowns
- Better documentation than alternatives

### Alternatives Considered
| Library | Status | Why Not Chosen |
|---------|--------|----------------|
| discord.py | Resumed but slower updates | py-cord has more features |
| nextcord | Active | Requires import changes |
| hikari | Active | Complete paradigm shift |

### Implementation Notes
```python
# Install
pip install py-cord

# Same import as discord.py
import discord
from discord.ext import commands, tasks
```

---

## 2. YouTube Download

### Decision: yt-dlp >= 2024.1.0

### Rationale
- Actively maintained (weekly releases)
- youtube-dl is effectively abandoned (last release Dec 2021)
- Better format selection, faster bug fixes
- Default in Debian 12+, Ubuntu 22.04+

### Alternatives Considered
| Library | Status | Why Not Chosen |
|---------|--------|----------------|
| youtube-dl | Stagnant | Months-long bug fix delays |
| pytube | Active | Less reliable, fewer formats |

### Implementation Notes
```python
import yt_dlp

ydl_opts = {
    'format': 'bestaudio/best',
    'postprocessors': [{
        'key': 'FFmpegExtractAudio',
        'preferredcodec': 'mp3',
        'preferredquality': '320',
    }],
    'outtmpl': '%(title)s.%(ext)s',
}

# Search (not just URL)
with yt_dlp.YoutubeDL(ydl_opts) as ydl:
    results = ydl.extract_info("ytsearch1:artist - song", download=False)
    ydl.download([results['entries'][0]['webpage_url']])
```

**Audio Quality**: YouTube max is ~160kbps opus. Converting to MP3 320k doesn't add quality but ensures DJ software compatibility.

---

## 3. BPM Detection

### Decision: aubio >= 0.4.9

### Rationale
- Written in C with Python bindings (~45MB peak memory)
- Available via `apt install python3-aubio` on Raspberry Pi OS
- Good accuracy (±1-2 BPM) for electronic music
- Real-time capable, streaming-friendly

### Alternatives Considered
| Library | Memory | Why Not Chosen |
|---------|--------|----------------|
| librosa | High (~200MB+) | Memory issues on Pi Zero |
| Essentia | Medium | Requires source compilation on ARM |
| madmom | High | Neural network, too heavy |

### Implementation Notes
```python
import aubio

def detect_bpm(filepath: str) -> float:
    win_s = 1024
    hop_s = 512
    samplerate = 44100

    src = aubio.source(filepath, samplerate, hop_s)
    tempo = aubio.tempo("default", win_s, hop_s, samplerate)

    beats = []
    while True:
        samples, read = src()
        is_beat = tempo(samples)
        if is_beat:
            beats.append(tempo.get_last_s())
        if read < hop_s:
            break

    return tempo.get_bpm()
```

**Caveat**: aubio may return half or double BPM. Post-process to normalize to 60-180 BPM range.

---

## 4. Key Detection

### Decision: Custom implementation using aubio pitch + Krumhansl-Schmuckler algorithm

### Rationale
- Essentia has best accuracy but won't compile easily on ARM
- Pure Python Krumhansl-Schmuckler achieves ~60-70% exact key accuracy
- Sufficient for DJ use (within 2 steps on Circle of Fifths is acceptable)

### Alternatives Considered
| Library | Accuracy | Why Not Chosen |
|---------|----------|----------------|
| Essentia KeyExtractor | Best | ARM compilation issues |
| librosa.feature.chroma | Good | Memory constraints |
| keyfinder | Good | C++ library, complex integration |

### Implementation Notes
```python
# Use aubio for pitch detection, then apply key-finding algorithm
# Or defer to P4/P5 on more powerful hardware
```

**Note**: For MVP, key detection can be simplified or deferred. BPM is more critical for DJ workflow.

---

## 5. Audio Fingerprinting (Duplicate Detection)

### Decision: pyacoustid >= 1.3.0 + chromaprint

### Rationale
- Chromaprint fingerprints are ~2.5KB per 2-minute track
- <100ms processing time per file
- Industry standard (used by MusicBrainz)
- Lightweight enough for Pi Zero

### Alternatives Considered
| Library | Memory | Why Not Chosen |
|---------|--------|----------------|
| Olaf | <512KB | Excellent but requires subprocess calls |
| dejavu | High | In-memory database, too heavy |

### Implementation Notes
```bash
# Install chromaprint library
sudo apt install libchromaprint-tools

# Python bindings
pip install pyacoustid
```

```python
import acoustid

def get_fingerprint(filepath: str) -> tuple[float, str]:
    duration, fingerprint = acoustid.fingerprint_file(filepath)
    return duration, fingerprint

def is_duplicate(fp1: str, fp2: str, threshold: float = 0.8) -> bool:
    # Compare fingerprints (would need fpcalc comparison)
    # For exact duplicates, string comparison works
    return fp1 == fp2
```

---

## 6. Pi Zero 2 W Deployment

### Decision: systemd service + autofs for NAS + ZRAM

### Rationale
- systemd is standard on Raspberry Pi OS
- autofs handles NAS disconnections gracefully (vs fstab)
- ZRAM effectively triples available RAM through compression

### Service Configuration
```ini
# /etc/systemd/system/djbot.service
[Unit]
Description=DJ Workflow Bot
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=pi
WorkingDirectory=/home/pi/djbot
ExecStart=/home/pi/djbot/venv/bin/python main.py
Restart=always
RestartSec=10
MemoryMax=400M
MemoryHigh=350M

[Install]
WantedBy=multi-user.target
```

### ZRAM Setup
```bash
sudo apt install zram-tools
# Or enable via raspi-config
```

### NAS Mount (autofs)
```bash
sudo apt install autofs nfs-common

# /etc/auto.master
/mnt/music  /etc/auto.music  --timeout=300

# /etc/auto.music (NFS example)
nas  -fstype=nfs,rw,soft,intr  192.168.1.100:/music
```

---

## 7. Long-Running Tasks in Discord Bot

### Decision: discord.ext.tasks + asyncio.Queue + run_in_executor

### Rationale
- Built-in task loop handles reconnection gracefully
- Queue decouples message handling from processing
- run_in_executor prevents blocking the event loop during CPU work

### Implementation Pattern
```python
from discord.ext import commands, tasks
import asyncio

class MusicCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.queue = asyncio.Queue()
        self.process_queue.start()

    @tasks.loop(seconds=5.0)
    async def process_queue(self):
        if not self.queue.empty():
            job = await self.queue.get()
            # Run CPU-bound work in executor
            result = await self.bot.loop.run_in_executor(
                None, self.download_and_analyze, job
            )
            await job.channel.send(f"✅ Done: {result}")

    @process_queue.before_loop
    async def before_process(self):
        await self.bot.wait_until_ready()
```

---

## 8. SQLite for Metadata

### Decision: SQLite3 (built-in) with simple repository pattern

### Rationale
- Zero dependencies (Python built-in)
- File-based, easy backup
- Sufficient for single-user, ~1000 songs
- No ORM needed for this scale

### Implementation Notes
- Store database file on SD card (not NAS) for reliability
- Audio files on NAS, metadata in local SQLite
- Simple repository class wrapping raw SQL

---

## Summary: Final Technology Stack

| Component | Technology | Version |
|-----------|------------|---------|
| Discord Bot | py-cord | >= 2.4.0 |
| YouTube Download | yt-dlp | >= 2024.1.0 |
| BPM Detection | aubio | >= 0.4.9 |
| Key Detection | Custom/Deferred | - |
| Fingerprinting | pyacoustid + chromaprint | >= 1.3.0 |
| Database | SQLite3 | built-in |
| Testing | pytest + pytest-asyncio | latest |
| Deployment | systemd + autofs + ZRAM | - |

### P4/P5 Offloading Options
For advanced features (set suggestions, structure detection):
1. **Local API**: Run analysis server on desktop/NAS, call from Pi
2. **Cloud Function**: AWS Lambda/Google Cloud Function for heavy analysis
3. **Hybrid**: Basic suggestions on Pi, advanced on external service
