"""Queue processor for download and analysis jobs."""

import asyncio
import logging
from typing import TYPE_CHECKING, Awaitable, Callable, Optional

from src.db.repository import SongRepository
from src.models import DownloadJob, JobStatus

if TYPE_CHECKING:
    from src.config import Config

logger = logging.getLogger(__name__)


class QueueProcessor:
    """Processes download and analysis jobs from an async queue.

    Jobs flow through states: queued → searching → downloading → analyzing → complete/failed
    """

    def __init__(
        self,
        repository: SongRepository,
        config: "Config",
        on_status_update: Optional[Callable[[DownloadJob, str], Awaitable[None]]] = None,
    ) -> None:
        """Initialize queue processor.

        Args:
            repository: Database repository for persistence.
            config: Application configuration.
            on_status_update: Async callback for status updates (for Discord messages).
        """
        self.repository = repository
        self.config = config
        self.on_status_update = on_status_update

        self._queue: asyncio.Queue[DownloadJob] = asyncio.Queue()
        self._running = False
        self._current_job: Optional[DownloadJob] = None
        self._task: Optional[asyncio.Task] = None

        # Handlers to be set by the application
        self.download_handler: Optional[Callable] = None
        self.fingerprint_handler: Optional[Callable] = None
        self.analysis_handler: Optional[Callable] = None
        self.organize_handler: Optional[Callable] = None

    async def start(self) -> None:
        """Start the queue processor background task."""
        if self._running:
            logger.warning("Queue processor already running")
            return

        self._running = True
        self._task = asyncio.create_task(self._process_loop())
        logger.info("Queue processor started")

        # Load any pending jobs from database
        await self._load_pending_jobs()

    async def stop(self) -> None:
        """Stop the queue processor gracefully."""
        self._running = False

        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass

        logger.info("Queue processor stopped")

    async def enqueue(self, job: DownloadJob) -> DownloadJob:
        """Add a job to the processing queue.

        Args:
            job: Download job to enqueue.

        Returns:
            Job with assigned ID.
        """
        # Persist job to database
        job = self.repository.create_job(job)
        logger.info(f"Job {job.id} created: {job.query}")

        # Add to in-memory queue
        await self._queue.put(job)

        return job

    def get_queue_size(self) -> int:
        """Get number of jobs waiting in queue."""
        return self._queue.qsize()

    def get_current_job(self) -> Optional[DownloadJob]:
        """Get the currently processing job."""
        return self._current_job

    async def _load_pending_jobs(self) -> None:
        """Load pending jobs from database on startup."""
        pending = self.repository.get_pending_jobs()
        for job in pending:
            await self._queue.put(job)
            logger.info(f"Loaded pending job {job.id}: {job.query}")

    async def _process_loop(self) -> None:
        """Main processing loop."""
        while self._running:
            try:
                # Wait for job with timeout to allow graceful shutdown
                try:
                    job = await asyncio.wait_for(self._queue.get(), timeout=5.0)
                except asyncio.TimeoutError:
                    continue

                self._current_job = job
                logger.info(f"Processing job {job.id}: {job.query}")

                try:
                    await self._process_job(job)
                except Exception as e:
                    logger.error(f"Job {job.id} failed: {e}")
                    job.mark_failed(str(e))
                    self.repository.update_job(job)
                    await self._notify_status(job, f'```diff\n> FAILED\n  {e}\n```')

                self._current_job = None
                self._queue.task_done()

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Queue processor error: {e}")
                await asyncio.sleep(1)

    async def _process_job(self, job: DownloadJob) -> None:
        """Process a single download job through all stages.

        Args:
            job: Job to process.
        """
        # Stage 1: Searching
        job.status = JobStatus.SEARCHING
        self.repository.update_job(job)
        await self._notify_status(job, f'```\n> SEARCH\n  {job.query}\n```')

        if not self.download_handler:
            raise RuntimeError("Download handler not configured")

        # Search and get video info
        video_info = await asyncio.get_event_loop().run_in_executor(
            None, self.download_handler.search, job.query
        )

        if not video_info:
            job.mark_failed(f'Could not find "{job.query}"')
            self.repository.update_job(job)
            await self._notify_status(
                job,
                f'```diff\n> NOT FOUND\n  {job.query}\n```'
            )
            return

        # Check for duplicates by YouTube ID
        existing = self.repository.get_song_by_youtube_id(video_info["id"])
        if existing:
            job.mark_complete(existing.id)
            self.repository.update_job(job)
            await self._notify_status(
                job,
                f"```\n> EXISTS\n  {existing.artist or 'Unknown'} - {existing.title}\n```"
            )
            return

        # Stage 2: Downloading
        job.status = JobStatus.DOWNLOADING
        self.repository.update_job(job)
        title = video_info.get("title", job.query)
        await self._notify_status(job, f'```\n> DOWNLOAD\n  {title}\n```')

        # Download audio
        song = await asyncio.get_event_loop().run_in_executor(
            None,
            self.download_handler.download,
            video_info,
            str(self.config.processing_path),
        )

        if not song:
            job.mark_failed("Download failed")
            self.repository.update_job(job)
            await self._notify_status(job, f'```diff\n- FAILED\n  Download error\n```')
            return

        # Save song to database
        song = self.repository.create_song(song)

        # Generate fingerprint for duplicate detection
        if self.fingerprint_handler:
            try:
                fingerprint = await asyncio.get_event_loop().run_in_executor(
                    None, self.fingerprint_handler.generate_fingerprint, song.file_path
                )
                if fingerprint:
                    # Check for audio duplicates
                    duplicate = self.repository.get_song_by_fingerprint(fingerprint)
                    if duplicate and duplicate.id != song.id:
                        # Mark as duplicate, keep original
                        job.mark_complete(duplicate.id)
                        self.repository.update_job(job)
                        await self._notify_status(
                            job,
                            f"```\n> DUPLICATE\n  {duplicate.artist or 'Unknown'} - {duplicate.title}\n```"
                        )
                        return

                    song.fingerprint = fingerprint
                    self.repository.update_song(song)
            except Exception as e:
                logger.warning(f"Fingerprint generation failed: {e}")

        # Stage 3: Analyzing (if handlers configured)
        if self.analysis_handler:
            job.status = JobStatus.ANALYZING
            self.repository.update_job(job)
            await self._notify_status(job, '```\n> ANALYZE\n```')

            try:
                analysis = await asyncio.get_event_loop().run_in_executor(
                    None, self.analysis_handler.analyze, song.file_path
                )

                if analysis:
                    analysis.song_id = song.id
                    self.repository.save_analysis(analysis)

                    # Organize into BPM folder if handler configured
                    if self.organize_handler:
                        new_path = await asyncio.get_event_loop().run_in_executor(
                            None,
                            self.organize_handler.move_to_bpm_folder,
                            song.file_path,
                            analysis.bpm,
                            song.title,
                            song.artist,
                        )
                        if new_path:
                            song.file_path = new_path

                    # Format completion message with analysis
                    key_str = analysis.key or "?"
                    completion_msg = (
                        f"```diff\n"
                        f"> ADDED\n"
                        f"──────────────────────────────\n"
                        f"  {song.artist or 'Unknown'} - {song.title}\n"
                        f"\n"
                        f"  BPM {analysis.bpm:.0f}  |  Key {key_str}  |  Energy {analysis.intensity}/10\n"
                        f"  {song.file_path}\n"
                        f"```"
                    )
                else:
                    completion_msg = (
                        f"```diff\n"
                        f"> ADDED\n"
                        f"──────────────────────────────\n"
                        f"  {song.title}\n"
                        f"  {song.file_path}\n"
                        f"```"
                    )

            except Exception as e:
                logger.warning(f"Analysis failed: {e}")
                completion_msg = (
                    f"```diff\n"
                    f"> ADDED (analysis error)\n"
                    f"──────────────────────────────\n"
                    f"  {song.title}\n"
                    f"  {song.file_path}\n"
                    f"```"
                )
        else:
            completion_msg = (
                f"```diff\n"
                f"> ADDED\n"
                f"──────────────────────────────\n"
                f"  {song.title}\n"
                f"  {song.file_path}\n"
                f"```"
            )

        # Mark song as ready
        from src.models import SongStatus
        song.status = SongStatus.READY
        self.repository.update_song(song)

        # Complete job
        job.mark_complete(song.id)
        self.repository.update_job(job)
        await self._notify_status(job, completion_msg)

    async def _notify_status(self, job: DownloadJob, message: str) -> None:
        """Send status update via callback if configured.

        Args:
            job: Job being processed.
            message: Status message to send.
        """
        if self.on_status_update:
            try:
                await self.on_status_update(job, message)
            except Exception as e:
                logger.error(f"Status update callback failed: {e}")
