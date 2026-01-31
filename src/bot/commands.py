"""Discord command handlers for DJ Bot."""

import logging
from typing import TYPE_CHECKING

import discord

if TYPE_CHECKING:
    from src.bot.client import DJBot

logger = logging.getLogger(__name__)


async def handle_command(
    bot: "DJBot",
    message: discord.Message,
    command: str,
    args: str,
) -> None:
    """Route and handle explicit commands.

    Args:
        bot: DJ Bot instance.
        message: Discord message.
        command: Command name (without !).
        args: Command arguments.
    """
    handlers = {
        "help": cmd_help,
        "status": cmd_status,
        "library": cmd_library,
        "list": cmd_library,  # Alias
        "info": cmd_info,
        "search": cmd_search,
        "bpm": cmd_bpm,
        "cancel": cmd_cancel,
        "stop": cmd_cancel,  # Alias
        "dl": cmd_download,
        "download": cmd_download,  # Alias
    }

    handler = handlers.get(command)
    if handler:
        await handler(bot, message, args)
    else:
        await message.channel.send(
            f"Unknown command: `!{command}`\nUse `!help` for available commands."
        )


async def cmd_help(bot: "DJBot", message: discord.Message, args: str) -> None:
    """Show help message with available commands."""
    help_text = """**DJ Bot Commands**

```
!dl <song>       - Download a song (e.g., !dl Daft Punk - Around the World)
!library [n]     - Show recent songs (default 5)
!status          - Bot and queue status
!search <query>  - Search your library
!info <song>     - Detailed song info
!bpm <range>     - Songs in BPM range (e.g., 125-130)
!cancel          - Cancel current download
!help            - This message
```
"""
    await message.channel.send(help_text)


async def cmd_status(bot: "DJBot", message: discord.Message, args: str) -> None:
    """Show bot and queue status."""
    import os
    import resource

    # Get memory usage
    memory_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024 / 1024
    if os.name == "posix":
        # macOS returns bytes, Linux returns KB
        import platform
        if platform.system() == "Darwin":
            memory_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024 / 1024
        else:
            memory_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024

    # Get queue info
    queue_size = bot.queue_processor.get_queue_size()
    current_job = bot.queue_processor.get_current_job()

    # Get storage info
    total_songs = bot.repository.get_total_songs()

    # Check NAS status
    nas_status = "[OK] Online" if bot.config.is_nas_available() else "[X] Offline"

    status_text = f"""**Bot Status**

[OK] Online | Memory: {memory_mb:.0f}MB / {bot.config.memory_max_mb}MB
Storage: {nas_status} | {total_songs} songs in library

**Queue:**
"""

    if current_job:
        status_text += f"  1. [...] Processing: \"{current_job.query}\"\n"

    if queue_size > 0:
        pending = bot.repository.get_pending_jobs()[:5]
        for i, job in enumerate(pending, start=2 if current_job else 1):
            status_text += f"  {i}. [>] Queued: \"{job.query}\"\n"
    elif not current_job:
        status_text += "  No jobs in queue\n"

    await message.channel.send(status_text)


async def cmd_library(bot: "DJBot", message: discord.Message, args: str) -> None:
    """Show recent songs in library."""
    try:
        limit = int(args) if args else 5
        limit = min(limit, 20)  # Cap at 20
    except ValueError:
        limit = 5

    results = bot.repository.get_recent_songs(limit)

    if not results:
        await message.channel.send("Library is empty. Send a song name to add one!")
        return

    total = bot.repository.get_total_songs()

    text = f"**Library** (showing last {len(results)}):\n\n"

    for i, (song, analysis) in enumerate(results, 1):
        if analysis:
            text += f"{i}. {song.artist or 'Unknown'} - {song.title} ({analysis.bpm:.0f} BPM, {analysis.key or '?'})\n"
        else:
            text += f"{i}. {song.artist or 'Unknown'} - {song.title}\n"

    text += f"\nTotal: {total} songs | Use `!library 20` for more"

    await message.channel.send(text)


async def cmd_info(bot: "DJBot", message: discord.Message, args: str) -> None:
    """Show detailed info for a song."""
    if not args:
        await message.channel.send("Usage: `!info <song name or ID>`")
        return

    # Search for song
    results = bot.repository.search_songs(args, limit=1)

    if not results:
        await message.channel.send(f"No song found matching \"{args}\"")
        return

    song, analysis = results[0]

    text = f"**{song.artist or 'Unknown'} - {song.title}**\n\n"

    if analysis:
        text += f"BPM: {analysis.bpm:.1f} (confidence: {analysis.bpm_confidence:.2f})\n"
        text += f"Key: {analysis.key or 'Unknown'}"
        if analysis.key_confidence:
            text += f" (confidence: {analysis.key_confidence:.2f})"
        text += f"\nEnergy: {analysis.intensity}/10\n"

    # Format duration
    mins, secs = divmod(song.duration_sec, 60)
    text += f"Duration: {mins}:{secs:02d}\n\n"

    text += f"File: `{song.file_path}`\n"
    text += f"URL: {song.youtube_url}\n"
    text += f"\nAdded: {song.created_at.strftime('%Y-%m-%d')}"

    await message.channel.send(text)


async def cmd_search(bot: "DJBot", message: discord.Message, args: str) -> None:
    """Search library for songs."""
    if not args:
        await message.channel.send("Usage: `!search <query>`")
        return

    results = bot.repository.search_songs(args, limit=10)

    if not results:
        await message.channel.send(f"No songs found matching \"{args}\"")
        return

    text = f"**Found {len(results)} songs matching \"{args}\":**\n\n"

    for i, (song, analysis) in enumerate(results, 1):
        if analysis:
            text += f"{i}. {song.artist or 'Unknown'} - {song.title} ({analysis.bpm:.0f} BPM)\n"
        else:
            text += f"{i}. {song.artist or 'Unknown'} - {song.title}\n"

    await message.channel.send(text)


async def cmd_bpm(bot: "DJBot", message: discord.Message, args: str) -> None:
    """List songs in a BPM range."""
    if not args:
        await message.channel.send("Usage: `!bpm <min>-<max>` (e.g., `!bpm 125-130`)")
        return

    # Parse BPM range
    try:
        if "-" in args:
            min_bpm, max_bpm = map(float, args.split("-"))
        else:
            # Single BPM - use bucket
            bpm = float(args)
            bucket_size = bot.config.bpm_bucket_size
            min_bpm = (int(bpm) // bucket_size) * bucket_size
            max_bpm = min_bpm + bucket_size
    except ValueError:
        await message.channel.send("Invalid BPM format. Use `!bpm 125-130` or `!bpm 128`")
        return

    results = bot.repository.get_songs_by_bpm_range(min_bpm, max_bpm)

    if not results:
        await message.channel.send(f"No songs in {min_bpm:.0f}-{max_bpm:.0f} BPM range")
        return

    text = f"**Songs in {min_bpm:.0f}-{max_bpm:.0f} BPM:**\n\n"

    for i, (song, analysis) in enumerate(results, 1):
        text += f"{i}. {song.artist or 'Unknown'} - {song.title} ({analysis.bpm:.0f}, {analysis.key or '?'})\n"

    text += f"\n{len(results)} songs in this range"

    await message.channel.send(text)


async def cmd_download(bot: "DJBot", message: discord.Message, args: str) -> None:
    """Download a song from YouTube."""
    if not args:
        await message.channel.send("Usage: `!dl <artist - song name>`")
        return

    await bot.handle_song_request(message, args)


async def cmd_cancel(bot: "DJBot", message: discord.Message, args: str) -> None:
    """Cancel the current download job."""
    import subprocess

    current_job = bot.queue_processor.get_current_job()

    if not current_job:
        await message.channel.send("No active download to cancel.")
        return

    # Kill any running yt-dlp process
    try:
        subprocess.run(["pkill", "-f", "yt-dlp"], capture_output=True)
    except Exception:
        pass

    # Clear the queue
    while not bot.queue_processor._queue.empty():
        try:
            bot.queue_processor._queue.get_nowait()
        except Exception:
            break

    await message.channel.send(f"Cancelled: \"{current_job.query}\"")
