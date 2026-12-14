from dataclasses import dataclass

from domain.youtube.job import Job


@dataclass(frozen=True)
class ListJobsResult:
    """Selectable jobs returned by a listing operation."""

    jobs: tuple[Job, ...]


@dataclass(frozen=True)
class GetJobResult:
    """Result of looking up a persisted job."""

    job: Job | None


@dataclass(frozen=True)
class CreateJobResult:
    """Newly created and persisted job."""

    job: Job


@dataclass(frozen=True)
class JobActionResult:
    """Job state returned after a successful action."""

    job: Job
