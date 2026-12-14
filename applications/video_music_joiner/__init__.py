"""Application that creates music videos and joins them into a compilation."""

from .input import VideoMusicJoinerInput
from .output import VideoMusicJoinerResult
from .processor import VideoMusicJoinerProcessor

__all__ = [
    "VideoMusicJoinerInput",
    "VideoMusicJoinerProcessor",
    "VideoMusicJoinerResult",
]
