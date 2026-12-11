from copy import deepcopy
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from uuid import uuid4


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class ActiveVideoJoinerJobError(Exception):
    def __init__(self, job_id: str) -> None:
        self.job_id = job_id
        super().__init__(f"Ya hay un trabajo activo: {job_id}")


@dataclass
class VideoJoinerPartProgress:
    index: int
    status: str = "pending"
    videos: list[str] = field(default_factory=list)
    output_path: str | None = None
    timestamps_path: str | None = None
    error_message: str | None = None


@dataclass
class VideoJoinerJobProgress:
    job_id: str
    status: str = "queued"
    created_at: str = field(default_factory=_now)
    updated_at: str = field(default_factory=_now)
    videos_dir: str = ""
    output_dir: str = ""
    total_videos: int = 0
    total_parts: int = 0
    completed_parts: int = 0
    failed_parts: int = 0
    message: str = "Trabajo en espera"
    error_message: str | None = None
    parts: list[VideoJoinerPartProgress] = field(default_factory=list)


class VideoJoinerJobRegistry:
    def __init__(self) -> None:
        self._lock = RLock()
        self._jobs: dict[str, VideoJoinerJobProgress] = {}

    def create_job(self, *, videos_dir: Path, output_dir: Path) -> str:
        with self._lock:
            active = next((job for job in self._jobs.values() if job.status in {"queued", "running"}), None)
            if active is not None:
                raise ActiveVideoJoinerJobError(active.job_id)
            job_id = uuid4().hex
            self._jobs[job_id] = VideoJoinerJobProgress(
                job_id=job_id, videos_dir=str(videos_dir), output_dir=str(output_dir),
            )
            return job_id

    def get_job(self, job_id: str) -> VideoJoinerJobProgress | None:
        with self._lock:
            job = self._jobs.get(job_id)
            return deepcopy(job) if job is not None else None

    def job_started(self, job_id: str, *, videos_dir: Path, output_dir: Path, total_videos: int, total_parts: int) -> None:
        with self._lock:
            job = self._require(job_id)
            job.status = "running"
            job.videos_dir = str(videos_dir)
            job.output_dir = str(output_dir)
            job.total_videos = total_videos
            job.total_parts = total_parts
            job.parts = [VideoJoinerPartProgress(index=i) for i in range(1, total_parts + 1)]
            job.message = "Uniendo vídeos"
            self._touch(job)

    def part_started(self, job_id: str, *, index: int, videos: list[Path], output_path: Path) -> None:
        with self._lock:
            part = self._part(job_id, index)
            part.status = "running"
            part.videos = [str(path) for path in videos]
            part.output_path = str(output_path)
            job = self._require(job_id)
            job.message = f"Procesando parte {index} de {job.total_parts}"
            self._touch(job)

    def part_completed(self, job_id: str, *, index: int, output_path: Path, timestamps_path: Path) -> None:
        with self._lock:
            job = self._require(job_id)
            part = self._part(job_id, index)
            part.status = "completed"
            part.output_path = str(output_path)
            part.timestamps_path = str(timestamps_path)
            job.completed_parts += 1
            job.message = f"Parte {index} completada"
            self._touch(job)

    def part_failed(self, job_id: str, *, index: int, output_path: Path, error: Exception) -> None:
        with self._lock:
            job = self._require(job_id)
            part = self._part(job_id, index)
            part.status = "failed"
            part.output_path = str(output_path)
            part.error_message = str(error)
            job.failed_parts += 1
            job.message = f"Falló la parte {index}"
            self._touch(job)

    def job_completed(self, job_id: str, *, output_dir: Path) -> None:
        with self._lock:
            job = self._require(job_id)
            job.status = "completed"
            job.output_dir = str(output_dir)
            job.message = "Procesamiento finalizado"
            self._touch(job)

    def job_failed(self, job_id: str, error: Exception) -> None:
        with self._lock:
            job = self._require(job_id)
            job.status = "failed"
            job.error_message = str(error)
            job.message = "El procesamiento ha fallado"
            self._touch(job)

    def _require(self, job_id: str) -> VideoJoinerJobProgress:
        if job_id not in self._jobs:
            raise KeyError(f"Trabajo desconocido: {job_id}")
        return self._jobs[job_id]

    def _part(self, job_id: str, index: int) -> VideoJoinerPartProgress:
        job = self._require(job_id)
        if not 1 <= index <= len(job.parts):
            raise IndexError(f"Índice de parte inválido: {index}")
        return job.parts[index - 1]

    @staticmethod
    def _touch(job: VideoJoinerJobProgress) -> None:
        job.updated_at = _now()
