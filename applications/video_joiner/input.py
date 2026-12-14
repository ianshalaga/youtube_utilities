from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class VideoJoinerInput:
    """Values required to execute the Video Joiner use case."""

    videos_dir: Path
    output_dir: Path
    base_name: str
    max_items_per_dir: int
    target_duration: float | None = None
    end_screens_dir: Path | None = None
    random_end_screen: bool = False
    timestamps_prefix: str = ""
    timestamps_secuence: bool = True
    extra_description: str | None = None
    recursive: bool = False
