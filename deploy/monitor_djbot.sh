#!/bin/bash
# Monitor script for DJ Bot
# Add to crontab: */5 * * * * /home/admin/djbot/deploy/monitor_djbot.sh >> /tmp/djbot_monitor.log 2>&1

SCRIPT_NAME="src.main"
BOT_DIR="/home/admin/djbot"
LOG_FILE="/tmp/djbot.log"

# Check if the bot is running
if pgrep -f "python.*$SCRIPT_NAME" > /dev/null; then
    echo "$(date): DJ Bot is running"
else
    echo "$(date): DJ Bot not running, starting..."
    cd "$BOT_DIR"
    source venv/bin/activate
    nohup python -m src.main >> "$LOG_FILE" 2>&1 &
    echo "$(date): DJ Bot started with PID $!"
fi
