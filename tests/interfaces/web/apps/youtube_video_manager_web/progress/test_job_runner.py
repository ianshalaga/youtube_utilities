from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from applications.youtube_video_manager.input import (
    CreateJobInput,
    ContinuePendingJobInput,
)
from interfaces.web.apps.youtube_video_manager_web.progress import job_runner
from interfaces.web.apps.youtube_video_manager_web.progress.job_progress import (
    YouTubeVideoManagerJobRegistry,
)


def test_runner_uses_and_closes_a_worker_local_session(monkeypatch) -> None:
    registry = YouTubeVideoManagerJobRegistry()
    task_id = registry.create_task("CreateJobInput")
    session = Mock()
    processor = Mock()
    processor.create_and_save_job.return_value = SimpleNamespace(
        job=SimpleNamespace(id=52)
    )
    processor_factory = Mock()
    processor_factory.create_processor.return_value = processor
    monkeypatch.setattr(job_runner, "job_registry", registry)
    monkeypatch.setattr(job_runner, "SessionLocal", Mock(return_value=session))
    monkeypatch.setattr(job_runner, "ConfigManager", Mock())
    monkeypatch.setattr(
        job_runner,
        "YouTubeVideoManagerProcessorFactory",
        processor_factory,
    )

    job_runner.run_youtube_video_manager_task(
        task_id,
        CreateJobInput(manifest_path=Path("album.yaml")),
    )

    session.close.assert_called_once_with()
    processor.create_and_save_job.assert_called_once_with(
        CreateJobInput(manifest_path=Path("album.yaml"))
    )
    processor_factory.create_processor.assert_called_once()
    task = registry.get_task(task_id)
    assert task is not None
    assert task.status == "completed"
    assert task.job_id == 52


def test_runner_records_action_failures_and_still_closes_session(monkeypatch) -> None:
    registry = YouTubeVideoManagerJobRegistry()
    task_id = registry.create_task("ContinuePendingJobInput")
    session = Mock()
    processor = Mock()
    processor.continue_pending_job.side_effect = RuntimeError("API unavailable")
    processor_factory = Mock()
    processor_factory.create_processor.return_value = processor
    monkeypatch.setattr(job_runner, "job_registry", registry)
    monkeypatch.setattr(job_runner, "SessionLocal", Mock(return_value=session))
    monkeypatch.setattr(job_runner, "ConfigManager", Mock())
    monkeypatch.setattr(
        job_runner,
        "YouTubeVideoManagerProcessorFactory",
        processor_factory,
    )

    job_runner.run_youtube_video_manager_task(
        task_id,
        ContinuePendingJobInput(job_id=52),
    )

    session.close.assert_called_once_with()
    task = registry.get_task(task_id)
    assert task is not None
    assert task.status == "failed"
    assert task.error_message == "API unavailable"
