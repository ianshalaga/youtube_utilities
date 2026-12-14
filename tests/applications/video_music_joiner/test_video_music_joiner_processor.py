from pathlib import Path
from unittest.mock import Mock

from applications.video_joiner.input import VideoJoinerInput
from applications.video_joiner.output import VideoJoinerResult
from applications.video_music.input import VideoMusicInput
from applications.video_music_joiner.input import VideoMusicJoinerInput
from applications.video_music_joiner.processor import VideoMusicJoinerProcessor


def test_processor_passes_normalized_input_to_video_joiner() -> None:
    music_input = VideoMusicInput(
        max_items_per_dir=4,
        audios_dir=Path("audios"),
        video_path=Path("base.mp4"),
        output_dir=Path("music-videos"),
    )
    input_data = VideoMusicJoinerInput(
        video_music=music_input,
        joiner_output_dir=Path("compilations"),
        video_name="Compilation",
        joiner_max_items_per_dir=2,
        target_duration=600,
        end_screens_dir=Path("end-screens"),
        random_end_screen=True,
        timestamps_prefix="Track",
        timestamps_secuence=False,
        extra_description="Extra info",
    )
    music_result = object()
    music_processor = Mock()
    music_processor.process.return_value = music_result
    joiner_processor = Mock()
    joiner_result = VideoJoinerResult(
        videos_dir=music_input.output_dir,
        output_dir=input_data.joiner_output_dir,
        total_videos=0,
        parts=(),
    )
    joiner_processor.process.return_value = joiner_result
    processor = VideoMusicJoinerProcessor(
        video_music_processor=music_processor,
        video_joiner_processor=joiner_processor,
    )

    result = processor.process(input_data)

    music_processor.process.assert_called_once_with(music_input)
    joiner_processor.process.assert_called_once_with(
        VideoJoinerInput(
            videos_dir=music_input.output_dir,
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
        ),
    )
    assert result.video_music is music_result
    assert result.video_joiner is joiner_result
    assert result.joiner_output_dir == input_data.joiner_output_dir
