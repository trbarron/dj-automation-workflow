"""Main entry point for DJ Bot."""

import asyncio
import logging
import signal
import sys
from pathlib import Path

from src.bot import DJBot
from src.config import load_config
from src.db import SongRepository, init_db
from src.queue import QueueProcessor

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)-8s %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


def main() -> None:
    """Main entry point."""
    logger.info("DJ Bot starting...")

    # Load configuration
    try:
        config = load_config()
    except ValueError as e:
        logger.error(f"Configuration error: {e}")
        sys.exit(1)

    # Ensure directories exist
    config.ensure_directories()

    # Check NAS availability
    if not config.is_nas_available():
        logger.warning(f"NAS not available at {config.music_path}")
        logger.warning("Downloads will be queued locally")

    # Initialize database
    logger.info(f"Initializing database at {config.db_path}")
    conn = init_db(config.db_path)
    repository = SongRepository(conn)

    # Initialize queue processor
    queue_processor = QueueProcessor(repository, config)

    # Initialize bot
    bot = DJBot(config, repository, queue_processor)

    # Set up handlers (will be configured after imports)
    _setup_handlers(bot, queue_processor, config)

    # Set up signal handlers for graceful shutdown
    def signal_handler(sig, frame):
        logger.info("Received shutdown signal")
        asyncio.create_task(bot.close())

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    # Run bot
    logger.info("Starting Discord bot...")
    try:
        bot.run(config.discord_token)
    except Exception as e:
        logger.error(f"Bot error: {e}")
        sys.exit(1)
    finally:
        conn.close()
        logger.info("DJ Bot shutdown complete")


def _setup_handlers(bot: DJBot, queue_processor: QueueProcessor, config) -> None:
    """Set up download, analysis, and organization handlers.

    Args:
        bot: DJ Bot instance.
        queue_processor: Queue processor instance.
        config: Application configuration.
    """
    # Import handlers (may not be available yet in early phases)
    try:
        from src.downloader.youtube import YouTubeDownloader
        queue_processor.download_handler = YouTubeDownloader(config)
        logger.info("YouTube downloader configured")
    except ImportError:
        logger.warning("YouTube downloader not available")

    try:
        from src.analyzer.fingerprint import Fingerprinter
        queue_processor.fingerprint_handler = Fingerprinter()
        logger.info("Audio fingerprinter configured")
    except ImportError:
        logger.warning("Audio fingerprinter not available")

    try:
        from src.analyzer import AudioAnalyzer

        queue_processor.analysis_handler = AudioAnalyzer()
        logger.info("Audio analyzer configured")
    except ImportError:
        logger.warning("Audio analyzer not available")

    try:
        from src.organizer.folders import FolderOrganizer
        queue_processor.organize_handler = FolderOrganizer(config)
        logger.info("Folder organizer configured")
    except ImportError:
        logger.warning("Folder organizer not available")


if __name__ == "__main__":
    main()
