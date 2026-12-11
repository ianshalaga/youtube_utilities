from pathlib import Path
from threading import RLock
from uuid import uuid4

from interfaces.web.apps.video_joiner_web.progress.job_progress import (
    VideoJoinerJobRegistry,
)
from interfaces.web.apps.video_music_web.progress.job_progress import (
    VideoMusicJobRegistry,
)


class ActiveVideoMusicJoinerJobError(Exception):
    def __init__(self, job_id: str) -> None:
        self.job_id = job_id
        super().__init__(f"Ya hay un trabajo activo: {job_id}")


class VideoMusicJoinerJobRegistry:
    """Combine the existing progress registries under one workflow ID."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._jobs: dict[str, dict[str, str | None]] = {}
        self.music_jobs = VideoMusicJobRegistry()
        self.joiner_jobs = VideoJoinerJobRegistry()

    def create_job(
        self,
        *,
        video_path: Path,
        audios_dir: Path,
        videos_dir: Path,
        joiner_output_dir: Path,
        max_items_per_dir: int,
    ) -> str:
        with self._lock:
            for job_id in self._jobs:
                snapshot = self.get_job(job_id)
                if snapshot and snapshot["status"] in {"queued", "running"}:
                    raise ActiveVideoMusicJoinerJobError(job_id)

            workflow_id = uuid4().hex
            music_id = self.music_jobs.create_job(
                video_path=video_path,
                audios_dir=audios_dir,
                output_dir=videos_dir,
                max_items_per_dir=max_items_per_dir,
            )
            joiner_id = self.joiner_jobs.create_job(
                videos_dir=videos_dir,
                output_dir=joiner_output_dir,
            )
            self._jobs[workflow_id] = {
                "music_job_id": music_id,
                "joiner_job_id": joiner_id,
                "error_message": None,
            }
            return workflow_id

    def child_job_ids(self, workflow_id: str) -> tuple[str, str] | None:
        with self._lock:
            item = self._jobs.get(workflow_id)
            if item is None:
                return None
            return item["music_job_id"], item["joiner_job_id"]

    def fail_job(self, workflow_id: str, error: Exception) -> None:
        with self._lock:
            item = self._jobs.get(workflow_id)
            if item is not None:
                item["error_message"] = str(error)

    def get_job(self, workflow_id: str) -> dict | None:
        with self._lock:
            item = self._jobs.get(workflow_id)
            if item is None:
                return None
            music = self.music_jobs.get_job(item["music_job_id"])
            joiner = self.joiner_jobs.get_job(item["joiner_job_id"])
            if music is None or joiner is None:
                return None

            error = item["error_message"] or music.error_message or joiner.error_message
            if error:
                stage = "video_music" if music.status != "completed" else "video_joiner"
                status, message = "failed", "El flujo combinado ha fallado"
            elif music.status == "failed":
                status, stage, message = "failed", "video_music", music.message
            elif music.status != "completed":
                status, stage, message = music.status, "video_music", music.message
            elif joiner.status == "failed":
                status, stage, message = "failed", "video_joiner", joiner.message
            elif joiner.status == "completed":
                status, stage, message = "completed", "completed", "Flujo combinado finalizado"
            else:
                status, stage, message = joiner.status, "video_joiner", joiner.message

            from dataclasses import asdict

            return {
                "job_id": workflow_id,
                "status": status,
                "stage": stage,
                "message": message,
                "error_message": error,
                "music": asdict(music),
                "joiner": asdict(joiner),
            }
