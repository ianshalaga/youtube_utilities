from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

from django.test import RequestFactory

from applications.video_joiner.input import VideoJoinerInput
from interfaces.web.apps.video_joiner_web import views


def test_post_converts_valid_form_to_application_input(
    tmp_path: Path,
    monkeypatch,
) -> None:
    videos_dir = tmp_path / "videos"
    videos_dir.mkdir()
    config = SimpleNamespace(update_video_joiner_defaults=Mock())
    job_registry = Mock()
    job_registry.create_job.return_value = "job-1"
    thread = Mock()
    monkeypatch.setattr(views, "ConfigManager", Mock(return_value=config))
    monkeypatch.setattr(views, "job_registry", job_registry)
    monkeypatch.setattr(views, "Thread", thread)

    request = RequestFactory().post(
        "/video-joiner/",
        {
            "videos_dir": str(videos_dir),
            "video_name": "Compilation",
            "output_dir": "joined",
            "max_items_per_dir": "3",
            "target_duration": "600",
            "end_screens_dir": "",
            "random_end_screen": "on",
            "timestamps_secuence": "on",
            "timestamps_prefix": "Track",
            "extra_description": "Extra info",
        },
    )

    response = views.IndexView().post(request)

    expected_input = VideoJoinerInput(
        videos_dir=videos_dir,
        output_dir=videos_dir / "joined",
        base_name="Compilation",
        max_items_per_dir=3,
        target_duration=600,
        random_end_screen=True,
        timestamps_prefix="Track",
        timestamps_secuence=True,
        extra_description="Extra info",
    )
    job_registry.create_job.assert_called_once_with(
        videos_dir=videos_dir,
        output_dir=videos_dir / "joined",
    )
    thread.assert_called_once_with(
        target=views.run_video_joiner_job,
        args=("job-1", expected_input),
        daemon=True,
    )
    assert response.status_code == 302
