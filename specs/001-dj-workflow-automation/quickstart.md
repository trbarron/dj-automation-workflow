# Quickstart: DJ Workflow Automation

**Date**: 2025-01-29
**Branch**: `001-dj-workflow-automation`

This guide covers setting up the DJ bot on a Raspberry Pi Zero 2 W.

---

## Prerequisites

### Hardware
- Raspberry Pi Zero 2 W
- 16GB+ microSD card (32GB recommended)
- Power supply (5V/2.5A)
- Network access (WiFi)
- NAS or network share for music storage

### Accounts
- Discord account
- Discord bot token (from [Discord Developer Portal](https://discord.com/developers/applications))

---

## Step 1: Prepare Raspberry Pi

### Flash Raspberry Pi OS Lite

1. Download [Raspberry Pi Imager](https://www.raspberrypi.com/software/)
2. Choose: Raspberry Pi OS Lite (64-bit)
3. Configure WiFi and SSH in imager settings
4. Flash to SD card

### First Boot Setup

```bash
# SSH into Pi (find IP from router or use raspberrypi.local)
ssh pi@raspberrypi.local

# Update system
sudo apt update && sudo apt upgrade -y

# Install dependencies
sudo apt install -y python3-pip python3-venv python3-aubio \
    libchromaprint-tools ffmpeg git autofs nfs-common

# Enable ZRAM for better memory management
sudo apt install -y zram-tools
sudo systemctl enable zram-swap
sudo reboot
```

---

## Step 2: Configure Network Storage

### Option A: NFS Mount (Linux NAS)

```bash
# Create mount point
sudo mkdir -p /mnt/music

# Configure autofs
sudo nano /etc/auto.master
# Add line:
/mnt/music  /etc/auto.music  --timeout=300

sudo nano /etc/auto.music
# Add line (replace with your NAS IP and share):
nas  -fstype=nfs,rw,soft,intr  192.168.1.100:/volume1/music

# Start autofs
sudo systemctl enable autofs
sudo systemctl start autofs

# Test mount
ls /mnt/music/nas
```

### Option B: SMB/CIFS Mount (Windows/Synology)

```bash
# Create credentials file
sudo nano /home/pi/.smbcreds
# Add:
username=your_user
password=your_password

sudo chmod 600 /home/pi/.smbcreds

# Configure autofs
sudo nano /etc/auto.music
# Add line (use numeric uid/gid, typically 1000 for default user):
nas  -fstype=cifs,credentials=/home/pi/.smbcreds,uid=1000,gid=1000,file_mode=0775,dir_mode=0775  ://192.168.1.100/music
```

---

## Step 3: Create Discord Bot

1. Go to [Discord Developer Portal](https://discord.com/developers/applications)
2. Click "New Application" → Name it "DJ Bot"
3. Go to "Bot" tab → "Add Bot"
4. Copy the **Token** (keep this secret!)
5. Enable these Privileged Gateway Intents:
   - Message Content Intent
6. Go to "OAuth2" → "URL Generator"
   - Scopes: `bot`
   - Bot Permissions: `Send Messages`, `Read Message History`, `Embed Links`
7. Copy the generated URL and open it to invite bot to your server

---

## Step 4: Install DJ Bot

```bash
# Clone repository
cd /home/pi
git clone https://github.com/YOUR_REPO/music-analysis.git djbot
cd djbot

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create config file
cp config.example.py config.py
nano config.py
```

### Configure config.py

```python
# Discord
DISCORD_TOKEN = "your_bot_token_here"
DISCORD_CHANNEL_ID = 123456789  # Optional: restrict to specific channel

# Storage paths
MUSIC_PATH = "/mnt/music/nas"
DB_PATH = "/home/pi/djbot/data/djbot.db"

# Analysis settings
BPM_MIN = 60
BPM_MAX = 180
BPM_BUCKET_SIZE = 5  # 5 BPM increments for folders
```

---

## Step 5: Initialize Database

```bash
# Ensure data directory exists
mkdir -p /home/pi/djbot/data

# Initialize database (creates tables)
python -c "from src.db.repository import init_db; init_db()"
```

---

## Step 6: Test Run

```bash
# Activate venv if not active
source /home/pi/djbot/venv/bin/activate

# Run bot
python -m src.main
```

Expected output:
```
2025-01-28 12:00:00 INFO     Bot starting...
2025-01-28 12:00:01 INFO     Connected to Discord as DJ Bot#1234
2025-01-28 12:00:01 INFO     Ready! Monitoring for messages.
```

Send a test command to your bot in Discord:
```
!dl Daft Punk - Around the World
```

---

## Step 7: Set Up Systemd Service

```bash
# Create service file
sudo nano /etc/systemd/system/djbot.service
```

Paste:
```ini
[Unit]
Description=DJ Workflow Bot
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=pi
WorkingDirectory=/home/pi/djbot
ExecStart=/home/pi/djbot/venv/bin/python -m src.main
Restart=always
RestartSec=10
MemoryMax=400M
MemoryHigh=350M
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl daemon-reload
sudo systemctl enable djbot
sudo systemctl start djbot

# Check status
sudo systemctl status djbot

# View logs
sudo journalctl -u djbot -f
```

---

## Verification Checklist

- [ ] Pi boots and connects to WiFi
- [ ] NAS mount works: `ls /mnt/music/nas`
- [ ] Bot connects to Discord (check logs)
- [ ] `!dl <song>` command triggers download
- [ ] MP3 file appears in correct BPM folder
- [ ] Analysis data shown in Discord response
- [ ] Bot survives reboot: `sudo reboot`

---

## Troubleshooting

### Bot won't start
```bash
# Check logs
sudo journalctl -u djbot -n 50

# Common issues:
# - Invalid Discord token
# - Missing dependencies
# - NAS not mounted
```

### Memory errors
```bash
# Check memory
free -h

# Ensure ZRAM is active
swapon --show

# Should see /dev/zram0 with ~1GB
```

### NAS not mounting
```bash
# Check autofs status
sudo systemctl status autofs

# Test NFS manually
sudo mount -t nfs 192.168.1.100:/volume1/music /mnt/test

# Check permissions on NAS
```

### Download fails
```bash
# Test yt-dlp directly
yt-dlp -x --audio-format mp3 "ytsearch1:test song"

# Update yt-dlp (frequently needed)
pip install --upgrade yt-dlp
```

---

## Usage

Once running, use the `!dl` command to download songs:

```
!dl deadmau5 strobe
```

The bot will:
1. Search YouTube for the song
2. Download as MP3
3. Analyze BPM and key
4. Move to appropriate BPM folder
5. Reply with details

**Commands:**
- `!dl <song>` - Download a song (e.g., `!dl Daft Punk - Around the World`)
- `!library` - List recent songs
- `!status` - Check bot status
- `!search <query>` - Search your library
- `!bpm 125-130` - List songs in range
- `!cancel` - Cancel current download
- `!help` - Show all commands
