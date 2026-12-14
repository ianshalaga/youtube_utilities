from threading import Thread
from typing import TypeAlias

from applications.youtube_video_manager.input import (
    ContinuePendingJobInput,
    CreateJobInput,
    DeleteJobInput,
    RecoverRunningJobInput,
    RetryFailedJobInput,
    StartCreatedJobInput,
    UpdateFailedThumbnailInput,
)
from applications.youtube_video_manager.output import (
    CreateJobResult,
    JobActionResult,
)
from applications.youtube_video_manager.processor import (
    YouTubeVideoManagerProcessor,
)
from composition.youtube_video_manager import YouTubeVideoManagerProcessorFactory
from core.config_manager import ConfigManager
from services.youtube.storage.session import SessionLocal

from .progress_reporter import WebYouTubeVideoManagerReporter
from .runtime import job_registry

YouTubeVideoManagerTaskInput: TypeAlias = (
    CreateJobInput
    | StartCreatedJobInput
    | ContinuePendingJobInput
    | RetryFailedJobInput
    | UpdateFailedThumbnailInput
    | RecoverRunningJobInput
    | DeleteJobInput
)


def start_youtube_video_manager_task(
    input_data: YouTubeVideoManagerTaskInput,
) -> str:
    """Queue one operation on a daemon thread and return its progress ID."""
    task_id = job_registry.create_task(
        type(input_data).__name__,
        job_id=getattr(input_data, "job_id", None),
    )
    thread = Thread(
        target=run_youtube_video_manager_task,
        args=(task_id, input_data),
        daemon=True,
    )
    try:
        thread.start()
    except Exception as error:
        job_registry.task_failed(task_id, error)
        raise
    return task_id


def run_youtube_video_manager_task(
    task_id: str,
    input_data: YouTubeVideoManagerTaskInput,
) -> None:
    """Run with a SQLAlchemy session created and closed in this worker thread."""
    job_registry.task_started(task_id)
    session = None
    reporter = WebYouTubeVideoManagerReporter(
        task_id=task_id,
        registry=job_registry,
    )
    try:
        session = SessionLocal()
        processor = YouTubeVideoManagerProcessorFactory.create_processor(
            config=ConfigManager(),
            session=session,
            console=reporter,
        )
        result = _dispatch(processor, input_data)
        job_registry.task_completed(task_id, result)
    except Exception as error:
        job_registry.task_failed(task_id, error)
    finally:
        if session is not None:
            session.close()


def _dispatch(
    processor: YouTubeVideoManagerProcessor,
    input_data: YouTubeVideoManagerTaskInput,
) -> CreateJobResult | JobActionResult:
    if isinstance(input_data, CreateJobInput):
        return processor.create_and_save_job(input_data)
    if isinstance(input_data, StartCreatedJobInput):
        return processor.start_created_job(input_data)
    if isinstance(input_data, ContinuePendingJobInput):
        return processor.continue_pending_job(input_data)
    if isinstance(input_data, RetryFailedJobInput):
        return processor.retry_failed_job(input_data)
    if isinstance(input_data, UpdateFailedThumbnailInput):
        return processor.update_failed_thumbnail_and_retry(input_data)
    if isinstance(input_data, RecoverRunningJobInput):
        return processor.recover_running_job(input_data)
    if isinstance(input_data, DeleteJobInput):
        return processor.delete_job(input_data)
    raise TypeError(f"Unsupported web task input: {type(input_data).__name__}.")
