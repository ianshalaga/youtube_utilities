from applications.video_joiner.input import VideoJoinerInput
from applications.video_joiner.processor import VideoJoinerProcessor
from services.media.ffprobe_provider import FFProbeProvider
from services.media.video.mkvmerge_runner import MKVMergeRunner
from services.system.process_runner import ProcessRunner

from .progress_reporter import WebVideoJoinerProgressReporter
from .runtime import job_registry


def run_video_joiner_job(job_id: str, input_data: VideoJoinerInput) -> None:
    reporter = WebVideoJoinerProgressReporter(job_id=job_id, registry=job_registry)
    try:
        runner = ProcessRunner()
        processor = VideoJoinerProcessor(
            mkvmerge_runner=MKVMergeRunner(runner),
            ffprobe_provider=FFProbeProvider(runner),
            console=reporter,
        )
        processor.process(input_data)
    except Exception as error:
        job_registry.job_failed(job_id, error)
