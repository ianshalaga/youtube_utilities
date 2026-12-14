from dataclasses import dataclass
from pathlib import Path

from applications.video_music.input import VideoMusicInput


@dataclass(frozen=True)
class VideoMusicJoinerInput:
    """Inputs for the combined Video Music and Video Joiner workflow."""

    video_music: VideoMusicInput
    joiner_output_dir: Path
    video_name: str
    joiner_max_items_per_dir: int
    target_duration: float = 36000
    end_screens_dir: Path | None = None
    random_end_screen: bool = True
    timestamps_prefix: str = ""
    timestamps_secuence: bool = False
    extra_description: str = ""
