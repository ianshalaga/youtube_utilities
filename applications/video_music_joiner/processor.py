from pathlib import Path

from applications.video_music.processor import VideoMusicProcessor
from applications.video_music_joiner.input import VideoMusicJoinerInput
from applications.video_music_joiner.output import VideoMusicJoinerResult
from applications.video_joiner.input import VideoJoinerInput
from applications.video_joiner.output import VideoJoinerPartResult
from applications.video_joiner.processor import VideoJoinerProcessor
from services.media.video.joiner.track_list_file_builder import (
    TrackListFileBuilder,
)


class VideoMusicJoinerProcessor:
    """Run Video Music, then join all generated videos recursively."""

    def __init__(
        self,
        video_music_processor: VideoMusicProcessor,
        video_joiner_processor: VideoJoinerProcessor,
    ) -> None:
        self._video_music_processor = video_music_processor
        self._video_joiner_processor = video_joiner_processor
        self._track_list_builder = TrackListFileBuilder()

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
        joiner_result = self._video_joiner_processor.process(joiner_input)
        self._write_track_lists(
            output_dir=input_data.video_music.output_dir,
            parts=joiner_result.parts,
            total_parts=joiner_result.total_parts,
            compilation_name=input_data.video_name,
        )
        return VideoMusicJoinerResult(
            video_music=music_result,
            video_joiner=joiner_result,
        )

    def _write_track_lists(
        self,
        *,
        output_dir: Path,
        parts: tuple[VideoJoinerPartResult, ...],
        total_parts: int,
        compilation_name: str,
    ) -> None:
        for part in parts:
            filename = (
                "tracks.txt"
                if total_parts == 1
                else f"tracks ({part.index}-{total_parts}).txt"
            )
            self._track_list_builder.build(
                track_names=part.timestamp_names,
                compilation_name=compilation_name,
                output_path=output_dir / filename,
            )
