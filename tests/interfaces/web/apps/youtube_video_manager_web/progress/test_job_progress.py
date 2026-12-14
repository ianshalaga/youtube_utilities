import pytest

from interfaces.web.apps.youtube_video_manager_web.progress.job_progress import (
    ActiveYouTubeVideoManagerTaskError,
    YouTubeVideoManagerJobRegistry,
)


def test_registry_tracks_events_and_returns_detached_task_snapshots() -> None:
    registry = YouTubeVideoManagerJobRegistry()
    task_id = registry.create_task("CreateJobInput")

    registry.task_started(task_id)
    registry.record_event(task_id, "job_created", job_id=27)
    snapshot = registry.get_task(task_id)

    assert snapshot is not None
    assert snapshot.status == "running"
    assert snapshot.events[0].sequence == 1
    assert snapshot.events[0].details == {"job_id": 27}
    snapshot.events.clear()
    assert len(registry.get_task(task_id).events) == 1

    registry.task_completed(task_id, type("Result", (), {"job": type("Job", (), {"id": 27})()})())
    completed = registry.get_task(task_id)
    assert completed is not None
    assert completed.status == "completed"
    assert completed.job_id == 27


def test_registry_rejects_another_active_operation() -> None:
    registry = YouTubeVideoManagerJobRegistry()
    active_task_id = registry.create_task("RetryFailedJobInput")

    with pytest.raises(ActiveYouTubeVideoManagerTaskError) as error:
        registry.create_task("CreateJobInput")

    assert error.value.task_id == active_task_id
