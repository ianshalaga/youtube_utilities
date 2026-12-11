from applications.video_joiner.processor import VideoJoinerProcessor
from services.media.ffprobe_provider import FFProbeProvider
from services.media.video.mkvmerge_runner import MKVMergeRunner
from services.system.process_runner import ProcessRunner

from .progress_reporter import WebVideoJoinerProgressReporter
from .runtime import job_registry


def run_video_joiner_job(job_id: str, options: dict) -> None:
    reporter = WebVideoJoinerProgressReporter(job_id=job_id, registry=job_registry)
    try:
        runner = ProcessRunner()
        processor = VideoJoinerProcessor(
            mkvmerge_runner=MKVMergeRunner(runner),
            ffprobe_provider=FFProbeProvider(runner),
            max_items_per_dir=options["max_items_per_dir"],
            console=reporter,
        )
        processor.process(
            videos_dir=options["videos_dir"],
            output_dir=options["output_dir"],
            base_name=options["video_name"],
            target_duration=options["target_duration"],
            end_screens_dir=options["end_screens_dir"],
            random_end_screen=options["random_end_screen"],
            timestamps_prefix=options["timestamps_prefix"],
            timestamps_secuence=options["timestamps_secuence"],
            extra_description=options["extra_description"],
        )
    except Exception as error:
        job_registry.job_failed(job_id, error)
