from pathlib import Path
from types import SimpleNamespace

from interfaces.web.apps.youtube_video_manager_web.progress.job_progress import (
    YouTubeVideoManagerJobRegistry,
)
from interfaces.web.apps.youtube_video_manager_web.progress.progress_reporter import (
    WebYouTubeVideoManagerReporter,
)


def test_reporter_records_typed_workflow_events_as_plain_data() -> None:
    registry = YouTubeVideoManagerJobRegistry()
    task_id = registry.create_task("CreateJobInput")
    reporter = WebYouTubeVideoManagerReporter(
        task_id=task_id,
        registry=registry,
    )
    job = SimpleNamespace(id=41, name="Album", publication=None)

    reporter.job_created(job)
    reporter.video_id_fallback_started(Path("overrides.yaml"))
    reporter.operation_completed(
        SimpleNamespace(
            video=SimpleNamespace(video_id="youtube-1"),
            operation_type=SimpleNamespace(value="set_thumbnail"),
        )
    )

    task = registry.get_task(task_id)
    assert task is not None
    assert task.events[0].name == "job_created"
    assert task.events[0].details == {"job_id": 41, "job_name": "Album"}
    assert task.events[1].details == {"path": "overrides.yaml"}
    assert task.events[2].name == "operation_completed"
    assert task.events[2].details == {
        "video_id": "youtube-1",
        "operation_type": "set_thumbnail",
    }
