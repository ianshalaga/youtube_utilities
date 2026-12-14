from dataclasses import dataclass
from pathlib import Path

from domain.youtube.publication_settings import PublicationSettings


@dataclass(frozen=True)
class ListJobsInput:
    """Input for listing jobs that can be selected by the user."""


@dataclass(frozen=True)
class GetJobInput:
    """Input for looking up one persisted job."""

    job_id: int


@dataclass(frozen=True)
class CreateJobInput:
    """Input for creating a job from an album manifest."""

    manifest_path: Path


@dataclass(frozen=True)
class StartCreatedJobInput:
    """Input for scheduling and starting a newly created job."""

    job_id: int
    publication: PublicationSettings


@dataclass(frozen=True)
class ContinuePendingJobInput:
    """Input for continuing a job that was left pending."""

    job_id: int


@dataclass(frozen=True)
class RetryFailedJobInput:
    """Input for retrying the failed operation of a job."""

    job_id: int


@dataclass(frozen=True)
class UpdateFailedThumbnailInput:
    """Input for replacing a failed thumbnail operation's file path."""

    job_id: int
    thumbnail_path: Path


@dataclass(frozen=True)
class RecoverRunningJobInput:
    """Input for recovering a job interrupted while running."""

    job_id: int


@dataclass(frozen=True)
class DeleteJobInput:
    """Input for deleting a persisted failed or running job."""

    job_id: int
