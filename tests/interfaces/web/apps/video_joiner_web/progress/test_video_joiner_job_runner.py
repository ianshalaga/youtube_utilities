from pathlib import Path
from unittest.mock import Mock

from applications.video_joiner.input import VideoJoinerInput
from interfaces.web.apps.video_joiner_web.progress import job_runner


def test_job_runner_passes_application_input_to_processor(monkeypatch) -> None:
    input_data = VideoJoinerInput(
        videos_dir=Path("videos"),
        output_dir=Path("output"),
        base_name="Compilation",
        max_items_per_dir=2,
    )
    runner = object()
    reporter = object()
    processor = Mock()
    processor_factory = Mock(return_value=processor)
    monkeypatch.setattr(job_runner, "ProcessRunner", Mock(return_value=runner))
    monkeypatch.setattr(job_runner, "MKVMergeRunner", Mock())
    monkeypatch.setattr(job_runner, "FFProbeProvider", Mock())
    monkeypatch.setattr(
        job_runner,
        "WebVideoJoinerProgressReporter",
        Mock(return_value=reporter),
    )
    monkeypatch.setattr(job_runner, "VideoJoinerProcessor", processor_factory)
    registry = Mock()
    monkeypatch.setattr(job_runner, "job_registry", registry)

    job_runner.run_video_joiner_job("job-1", input_data)

    processor_factory.assert_called_once_with(
        mkvmerge_runner=job_runner.MKVMergeRunner.return_value,
        ffprobe_provider=job_runner.FFProbeProvider.return_value,
        console=reporter,
    )
    processor.process.assert_called_once_with(input_data)
    registry.job_failed.assert_not_called()
