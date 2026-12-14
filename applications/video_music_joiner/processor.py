from dataclasses import dataclass
from pathlib import Path

from applications.video_music.input import VideoMusicInput
from applications.video_music.output import VideoMusicResult
from applications.video_music.processor import VideoMusicProcessor
from applications.video_music_joiner.input import VideoMusicJoinerInput
from applications.video_joiner.processor import VideoJoinerProcessor
from applications.video_joiner.input import VideoJoinerInput


@dataclass(frozen=True)
class VideoMusicJoinerResult:
    """Results of both sequential application steps."""

    video_music: VideoMusicResult
    joiner_output_dir: Path


class VideoMusicJoinerProcessor:
    """Run Video Music, then join all generated videos recursively."""

    def __init__(
        self,
        video_music_processor: VideoMusicProcessor,
        video_joiner_processor: VideoJoinerProcessor,
    ) -> None:
        self._video_music_processor = video_music_processor
        self._video_joiner_processor = video_joiner_processor

    def process(self, input_data: VideoMusicJoinerInput) -> VideoMusicJoinerResult:
        music_result = self._video_music_processor.process(input_data.video_music)
        joiner_input = VideoJoinerInput(
            videos_dir=input_data.video_music.output_dir,
            output_dir=input_data.joiner_output_dir,
            base_name=input_data.video_name,
            max_items_per_dir=input_data.joiner_max_items_per_dir,
            target_duration=input_data.target_duration,
            end_screens_dir=input_data.end_screens_dir,
            random_end_screen=input_data.random_end_screen,
            timestamps_prefix=input_data.timestamps_prefix,
            timestamps_secuence=input_data.timestamps_secuence,
            extra_description=input_data.extra_description,
            recursive=True,
        )
        self._video_joiner_processor.process(joiner_input)
        return VideoMusicJoinerResult(
            video_music=music_result,
            joiner_output_dir=input_data.joiner_output_dir,
        )
