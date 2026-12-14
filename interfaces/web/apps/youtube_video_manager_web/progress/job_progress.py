from copy import deepcopy
from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import RLock
from uuid import uuid4


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class ActiveYouTubeVideoManagerTaskError(Exception):
    def __init__(self, task_id: str) -> None:
        self.task_id = task_id
        super().__init__(f"Ya hay una operación activa: {task_id}")


@dataclass(frozen=True)
class YouTubeVideoManagerEvent:
    sequence: int
    name: str
    created_at: str = field(default_factory=_now)
    details: dict[str, object] = field(default_factory=dict)


@dataclass
class YouTubeVideoManagerTaskProgress:
    task_id: str
    action: str
    status: str = "queued"
    created_at: str = field(default_factory=_now)
    updated_at: str = field(default_factory=_now)
    job_id: int | None = None
    message: str = "Operación en espera"
    error_message: str | None = None
    events: list[YouTubeVideoManagerEvent] = field(default_factory=list)


class YouTubeVideoManagerJobRegistry:
    """Thread-safe, in-memory progress snapshots for web initiated work."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._tasks: dict[str, YouTubeVideoManagerTaskProgress] = {}

    def create_task(self, action: str, *, job_id: int | None = None) -> str:
        with self._lock:
            active = next(
                (
                    task
                    for task in self._tasks.values()
                    if task.status in {"queued", "running"}
                ),
                None,
            )
            if active is not None:
                raise ActiveYouTubeVideoManagerTaskError(active.task_id)

            task_id = uuid4().hex
            self._tasks[task_id] = YouTubeVideoManagerTaskProgress(
                task_id=task_id,
                action=action,
                job_id=job_id,
            )
            return task_id

    def get_task(self, task_id: str) -> YouTubeVideoManagerTaskProgress | None:
        with self._lock:
            task = self._tasks.get(task_id)
            return deepcopy(task) if task is not None else None

    def task_started(self, task_id: str) -> None:
        with self._lock:
            task = self._require(task_id)
            task.status = "running"
            task.message = "Operación iniciada"
            self._touch(task)

    def record_event(
        self,
        task_id: str,
        name: str,
        **details: object,
    ) -> None:
        with self._lock:
            task = self._require(task_id)
            task.events.append(
                YouTubeVideoManagerEvent(
                    sequence=len(task.events) + 1,
                    name=name,
                    details=details,
                )
            )
            task.message = name.replace("_", " ").capitalize()
            self._touch(task)

    def task_completed(self, task_id: str, result: object) -> None:
        with self._lock:
            task = self._require(task_id)
            job = getattr(result, "job", None)
            if task.action != "DeleteJobInput":
                task.job_id = getattr(job, "id", None) or task.job_id
            task.status = "completed"
            task.message = "Operación finalizada"
            self._touch(task)

    def task_failed(self, task_id: str, error: Exception) -> None:
        with self._lock:
            task = self._require(task_id)
            task.status = "failed"
            task.error_message = str(error)
            task.message = "La operación ha fallado"
            self._touch(task)

    def _require(self, task_id: str) -> YouTubeVideoManagerTaskProgress:
        if task_id not in self._tasks:
            raise KeyError(f"Operación desconocida: {task_id}")
        return self._tasks[task_id]

    @staticmethod
    def _touch(task: YouTubeVideoManagerTaskProgress) -> None:
        task.updated_at = _now()
