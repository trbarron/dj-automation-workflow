#!/bin/bash
# Deploy DJ Bot to Raspberry Pi
set -e

PI_HOST="admin@raspberrypi.local"
REMOTE_DIR="/home/admin/djbot"

echo "Deploying to $PI_HOST..."

# Create remote directory if needed
ssh $PI_HOST "mkdir -p $REMOTE_DIR"

# Sync source code (excluding venv, cache, etc.)
rsync -avz --delete \
    --exclude '.venv/' \
    --exclude 'venv/' \
    --exclude '__pycache__/' \
    --exclude '*.pyc' \
    --exclude '.git/' \
    --exclude '.pytest_cache/' \
    --exclude 'data/' \
    --exclude '.env' \
    --exclude '*.db' \
    ./ $PI_HOST:$REMOTE_DIR/

echo "Restarting service..."
ssh $PI_HOST "sudo systemctl restart djbot 2>/dev/null || echo 'Service not installed yet'"

echo "Done! Check status with: ssh $PI_HOST 'sudo systemctl status djbot'"
