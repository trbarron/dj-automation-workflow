"""Discord bot client for DJ Bot."""

import logging
from typing import TYPE_CHECKING, Optional

import discord

from src.models import DownloadJob, JobStatus

if TYPE_CHECKING:
    from src.config import Config
    from src.db.repository import SongRepository
    from src.queue.processor import QueueProcessor

logger = logging.getLogger(__name__)


class DJBot(discord.Bot):
    """Discord bot for DJ workflow automation.

    Handles message-based song requests and explicit commands.
    """

    def __init__(
        self,
        config: "Config",
        repository: "SongRepository",
        queue_processor: "QueueProcessor",
        **kwargs,
    ) -> None:
        """Initialize DJ Bot.

        Args:
            config: Application configuration.
            repository: Database repository.
            queue_processor: Job queue processor.
            **kwargs: Additional arguments for discord.Bot.
        """
        intents = discord.Intents.default()
        intents.message_content = True

        super().__init__(intents=intents, **kwargs)

        self.config = config
        self.repository = repository
        self.queue_processor = queue_processor

        # Track status messages for editing
        self._status_messages: dict[int, discord.Message] = {}

        # Set up status update callback
        self.queue_processor.on_status_update = self._on_job_status_update

    async def on_ready(self) -> None:
        """Handle bot ready event."""
        logger.info(f"Connected to Discord as {self.user}")
        logger.info(f"Serving {len(self.guilds)} guilds")

        # Start queue processor
        await self.queue_processor.start()

    async def on_disconnect(self) -> None:
        """Handle disconnect event."""
        logger.warning("Disconnected from Discord")

    async def on_message(self, message: discord.Message) -> None:
        """Handle incoming messages.

        Messages starting with '!' are commands, others are song requests.

        Args:
            message: Discord message object.
        """
        # Ignore bot's own messages
        if message.author == self.user:
            return

        # Check if restricted to specific channel
        if self.config.discord_channel_id:
            if message.channel.id != self.config.discord_channel_id:
                return

        content = message.content.strip()

        # Ignore empty messages
        if not content:
            return

        # Handle explicit commands (must start with !)
        if content.startswith("!"):
            await self._handle_command(message, content)
            return

        # Ignore non-command messages (downloads require !dl command)

    async def handle_song_request(
        self, message: discord.Message, query: str
    ) -> None:
        """Handle a song download request.

        Args:
            message: Discord message.
            query: Search query (song name).
        """
        logger.info(f"Song request from {message.author}: {query}")

        # Create download job
        job = DownloadJob(
            query=query,
            discord_user_id=str(message.author.id),
            discord_channel_id=str(message.channel.id),
            status=JobStatus.QUEUED,
        )

        # Send initial status message
        status_msg = await message.channel.send(f'Queued: "{query}"')

        # Enqueue job
        job = await self.queue_processor.enqueue(job)

        # Track status message for updates
        self._status_messages[job.id] = status_msg

    async def _handle_command(
        self, message: discord.Message, content: str
    ) -> None:
        """Handle an explicit command.

        Args:
            message: Discord message.
            content: Command content (starts with !).
        """
        parts = content[1:].split(maxsplit=1)
        command = parts[0].lower()
        args = parts[1] if len(parts) > 1 else ""

        # Import commands module to avoid circular import
        from src.bot.commands import handle_command

        await handle_command(self, message, command, args)

    async def _on_job_status_update(self, job: DownloadJob, status: str) -> None:
        """Callback for job status updates.

        Updates the Discord status message for the job.

        Args:
            job: Download job.
            status: Status message text.
        """
        status_msg = self._status_messages.get(job.id)

        if status_msg:
            try:
                await status_msg.edit(content=status)
            except discord.NotFound:
                # Message was deleted
                pass
            except discord.HTTPException as e:
                logger.warning(f"Failed to update status message: {e}")

        # Clean up completed job messages after a delay
        if job.status in (JobStatus.COMPLETE, JobStatus.FAILED):
            self._status_messages.pop(job.id, None)

    async def close(self) -> None:
        """Clean up on bot shutdown."""
        await self.queue_processor.stop()
        await super().close()
