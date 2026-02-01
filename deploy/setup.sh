#!/bin/bash
# First-time setup on Raspberry Pi
set -e

DJBOT_DIR="/home/admin/djbot"

echo "=== DJ Bot Setup ==="

# Install system dependencies
echo "Installing system packages..."
sudo apt-get update
sudo apt-get install -y python3-pip python3-venv ffmpeg chromaprint-tools

# Create virtual environment
echo "Creating Python virtual environment..."
cd "$DJBOT_DIR"
python3 -m venv venv
source venv/bin/activate

# Install Python dependencies
echo "Installing Python dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# Create data directory
mkdir -p data

# Remind about .env file
if [ ! -f .env ]; then
    echo ""
    echo "WARNING: No .env file found!"
    echo "Create one with: nano $DJBOT_DIR/.env"
    echo "Required: DISCORD_TOKEN=your_token_here"
    echo ""
fi

# Install systemd service
echo "Installing systemd service..."
sudo cp deploy/djbot.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable djbot

echo ""
echo "=== Setup Complete ==="
echo "1. Create .env file with your DISCORD_TOKEN"
echo "2. Start with: sudo systemctl start djbot"
echo "3. View logs: journalctl -u djbot -f"
