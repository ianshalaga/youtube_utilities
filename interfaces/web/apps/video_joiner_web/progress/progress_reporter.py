from pathlib import Path

from applications.video_joiner.progress import VideoJoinerProgressReporter
from .job_progress import VideoJoinerJobRegistry


class WebVideoJoinerProgressReporter(VideoJoinerProgressReporter):
    def __init__(self, *, job_id: str, registry: VideoJoinerJobRegistry) -> None:
        self._job_id = job_id
        self._registry = registry

    def job_started(self, videos_dir: Path, output_dir: Path, total_videos: int, total_parts: int, target_duration: float | None) -> None:
        self._registry.job_started(self._job_id, videos_dir=videos_dir, output_dir=output_dir, total_videos=total_videos, total_parts=total_parts)

    def part_started(self, index: int, total_parts: int, videos: list[Path], output_path: Path) -> None:
        self._registry.part_started(self._job_id, index=index, videos=videos, output_path=output_path)

    def part_completed(self, index: int, total_parts: int, output_path: Path, timestamps_path: Path) -> None:
        self._registry.part_completed(self._job_id, index=index, output_path=output_path, timestamps_path=timestamps_path)

    def part_failed(self, index: int, total_parts: int, output_path: Path, error: Exception) -> None:
        self._registry.part_failed(self._job_id, index=index, output_path=output_path, error=error)

    def job_completed(self, total_parts: int, output_dir: Path) -> None:
        self._registry.job_completed(self._job_id, output_dir=output_dir)

    def job_failed(self, error: Exception) -> None:
        self._registry.job_failed(self._job_id, error)
