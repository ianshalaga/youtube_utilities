from dataclasses import dataclass
from pathlib import Path

from applications.video_joiner.output import VideoJoinerResult
from applications.video_music.output import VideoMusicResult


@dataclass(frozen=True)
class VideoMusicJoinerResult:
    """Results from video creation and the subsequent compilation join."""

    video_music: VideoMusicResult
    video_joiner: VideoJoinerResult

    @property
    def joiner_output_dir(self) -> Path:
        """Return the compilation output directory for existing callers."""
        return self.video_joiner.output_dir
