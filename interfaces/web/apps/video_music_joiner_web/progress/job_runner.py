from applications.video_joiner.processor import VideoJoinerProcessor
from applications.video_music_joiner.input import VideoMusicJoinerInput
from applications.video_music_joiner.processor import VideoMusicJoinerProcessor
from composition.video_music import VideoMusicProcessorFactory
from core.config_manager import ConfigManager
from services.media.ffprobe_provider import FFProbeProvider
from services.media.video.mkvmerge_runner import MKVMergeRunner
from services.system.process_runner import ProcessRunner

from interfaces.web.apps.video_joiner_web.progress.progress_reporter import (
    WebVideoJoinerProgressReporter,
)
from interfaces.web.apps.video_music_web.progress.progress_reporter import (
    WebVideoMusicProgressReporter,
)
from .runtime import job_registry


def run_video_music_joiner_job(
    workflow_id: str,
    input_data: VideoMusicJoinerInput,
    joiner_max_items_per_dir: int,
) -> None:
    child_ids = job_registry.child_job_ids(workflow_id)
    if child_ids is None:
        return
    music_id, joiner_id = child_ids
    try:
        config = ConfigManager()
        music_reporter = WebVideoMusicProgressReporter(
            job_id=music_id,
            registry=job_registry.music_jobs,
        )
        video_music_processor = VideoMusicProcessorFactory.create_processor(
            config,
            console=music_reporter,
        )

        runner = ProcessRunner()
        joiner_reporter = WebVideoJoinerProgressReporter(
            job_id=joiner_id,
            registry=job_registry.joiner_jobs,
        )
        video_joiner_processor = VideoJoinerProcessor(
            mkvmerge_runner=MKVMergeRunner(runner),
            ffprobe_provider=FFProbeProvider(runner),
            max_items_per_dir=joiner_max_items_per_dir,
            console=joiner_reporter,
        )
        processor = VideoMusicJoinerProcessor(
            video_music_processor=video_music_processor,
            video_joiner_processor=video_joiner_processor,
        )
        processor.process(input_data)
    except Exception as error:
        job_registry.fail_job(workflow_id, error)
