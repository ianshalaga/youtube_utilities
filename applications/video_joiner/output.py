from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class VideoJoinerPartResult:
    """Generated files and timestamp display names for one joined part."""

    index: int
    input_videos: tuple[Path, ...]
    # Formatted names in timestamp order, including configured numbering and
    # any end screen included in that part's timestamps.
    timestamp_names: tuple[str, ...]
    output_path: Path
    timestamps_path: Path


@dataclass(frozen=True)
class VideoJoinerResult:
    """Summary of a successful Video Joiner execution."""

    videos_dir: Path
    output_dir: Path
    total_videos: int
    parts: tuple[VideoJoinerPartResult, ...]

    @property
    def total_parts(self) -> int:
        return len(self.parts)
