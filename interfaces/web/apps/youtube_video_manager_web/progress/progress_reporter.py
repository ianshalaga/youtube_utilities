from pathlib import Path

from domain.youtube.job import Job
from domain.youtube.operation import Operation
from domain.youtube.video import Video
from services.youtube.reporter import YouTubeReporter

from .job_progress import YouTubeVideoManagerJobRegistry


class WebYouTubeVideoManagerReporter(YouTubeReporter):
    def __init__(
        self,
        *,
        task_id: str,
        registry: YouTubeVideoManagerJobRegistry,
    ) -> None:
        self._task_id = task_id
        self._registry = registry

    def job_created(self, job: Job) -> None:
        self._record("job_created", job_id=job.id, job_name=job.name)

    def created_job_starting(self, job: Job) -> None:
        self._record("created_job_starting", job_id=job.id, job_name=job.name)

    def publication_updated(self, job: Job) -> None:
        publication = job.publication
        self._record(
            "publication_updated",
            job_id=job.id,
            first_publish_at=(
                publication.first_publish_at.isoformat()
                if publication is not None
                else None
            ),
            timezone=(
                getattr(publication.timezone, "key", str(publication.timezone))
                if publication is not None
                else None
            ),
            interval_days=(
                publication.interval_days if publication is not None else None
            ),
        )

    def running_job_recovery_started(self, job: Job) -> None:
        self._record("running_job_recovery_started", job_id=job.id)

    def job_deleted(self, job: Job) -> None:
        self._record("job_deleted", job_id=job.id, job_name=job.name)

    def existing_job(self) -> None:
        self._record("existing_job_resuming")

    def retrying_job(self) -> None:
        self._record("retrying_job")

    def videos_missing_from_uploads(self, titles: tuple[str, ...]) -> None:
        self._record("videos_missing_from_uploads", titles=titles)

    def video_id_fallback_started(self, path: Path) -> None:
        self._record("video_id_fallback_started", path=str(path))

    def video_id_fallback_resolved(self, titles: tuple[str, ...]) -> None:
        self._record("video_id_fallback_resolved", titles=titles)

    def video_id_fallback_error(self, message: str) -> None:
        self._record("video_id_fallback_error", message=message)

    def video_id_fallback_failed(
        self,
        titles: tuple[str, ...],
        path: Path,
    ) -> None:
        self._record(
            "video_id_fallback_failed",
            titles=titles,
            path=str(path),
        )

    def video_started(self, video: Video, index: int, total: int) -> None:
        self._record(
            "video_started",
            video_id=video.video_id,
            title=video.metadata.title,
            index=index,
            total=total,
        )

    def operation_completed(self, operation: Operation) -> None:
        self._record(
            "operation_completed",
            video_id=operation.video.video_id,
            operation_type=operation.operation_type.value,
        )

    def operation_deferred(self, operation: Operation, reason: str) -> None:
        self._record(
            "operation_deferred",
            video_id=operation.video.video_id,
            operation_type=operation.operation_type.value,
            reason=reason,
        )

    def operation_attempt_failed(
        self,
        operation: Operation,
        attempt: int,
        error: Exception,
    ) -> None:
        self._record(
            "operation_attempt_failed",
            video_id=operation.video.video_id,
            operation_type=operation.operation_type.value,
            attempt=attempt,
            error=str(error),
        )

    def job_failed_on_operation(
        self,
        operation: Operation,
        error: Exception,
    ) -> None:
        self._record(
            "job_failed_on_operation",
            video_id=operation.video.video_id,
            operation_type=operation.operation_type.value,
            error=str(error),
        )

    def job_completed(self) -> None:
        self._record("job_completed")

    def job_quota_exceeded(self) -> None:
        self._record("job_quota_exceeded")

    def thumbnail_rate_limit_deferred(self, operation: Operation) -> None:
        self._record(
            "thumbnail_rate_limit_deferred",
            video_id=operation.video.video_id,
            operation_type=operation.operation_type.value,
        )

    def job_operations_deferred(self, count: int) -> None:
        self._record("job_operations_deferred", count=count)

    def job_failed(self) -> None:
        self._record("job_failed")

    def _record(self, name: str, **details: object) -> None:
        self._registry.record_event(self._task_id, name, **details)
