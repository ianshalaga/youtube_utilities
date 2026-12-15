import json
from types import SimpleNamespace
from unittest.mock import Mock

from django.test import RequestFactory

from applications.youtube_video_manager.input import (
    DeleteJobInput,
    RecoverRunningJobInput,
    RetryFailedJobInput,
    StartCreatedJobInput,
)
from domain.youtube.job import JobStatus
from domain.youtube.operation import OperationStatus, OperationType
from interfaces.web.apps.youtube_video_manager_web import views


def _job(status: JobStatus):
    operation = SimpleNamespace(
        video=SimpleNamespace(
            metadata=SimpleNamespace(title="Track title"),
            video_id="video-id",
        ),
        operation_type=OperationType.UPDATE_METADATA,
        status=(
            OperationStatus.FAILED
            if status is JobStatus.FAILED
            else OperationStatus.PENDING
        ),
    )
    return SimpleNamespace(
        id=19,
        name="Album job",
        status=status,
        operations=(operation,),
        publication=None,
    )


def test_index_lists_jobs_and_renders_create_action(monkeypatch) -> None:
    config = Mock()
    config.youtube_video_manager_album_manifest_path = "album.yaml"
    monkeypatch.setattr(views, "_list_jobs", lambda: ())
    monkeypatch.setattr(views, "ConfigManager", Mock(return_value=config))

    response = views.IndexView.as_view()(RequestFactory().get("/youtube-video-manager/"))

    assert response.status_code == 200
    assert b"Crear trabajo desde el manifiesto" in response.content
    assert b"Editar manifiesto" in response.content
    assert b'class="btn-primary manifest-action-button"' in response.content
    assert b'class="form-actions manifest-actions"' in response.content
    assert b"return_to=youtube_video_manager:index" in response.content
    assert b"album.yaml" in response.content


def test_created_job_post_maps_publication_form_to_application_input(
    monkeypatch,
) -> None:
    job = _job(JobStatus.CREATED)
    monkeypatch.setattr(views, "_get_job", lambda job_id: job)
    start_task = Mock(return_value="task-1")
    monkeypatch.setattr(views, "start_youtube_video_manager_task", start_task)
    request = RequestFactory().post(
        "/youtube-video-manager/jobs/19/",
        {
            "action": "start",
            "first_publish_at": "2026-12-20T18:30",
            "timezone": "Europe/Paris",
            "interval_days": "3",
        },
    )

    response = views.JobDetailView.as_view()(request, job_id=19)

    assert response.status_code == 302
    assert response.url.endswith("/tasks/task-1/")
    task_input = start_task.call_args.args[0]
    assert isinstance(task_input, StartCreatedJobInput)
    assert task_input.job_id == 19
    assert task_input.publication.interval_days == 3


def test_created_job_detail_shows_publication_before_operations(monkeypatch) -> None:
    monkeypatch.setattr(views, "_get_job", lambda job_id: _job(JobStatus.CREATED))

    response = views.JobDetailView.as_view()(
        RequestFactory().get("/youtube-video-manager/jobs/19/"),
        job_id=19,
    )

    assert response.status_code == 200
    content = response.content.decode()
    assert content.index("Programación de publicación") < content.index(
        "Operaciones"
    )


def test_job_context_localizes_operation_statuses() -> None:
    job = _job(JobStatus.CREATED)
    expected_labels = {
        OperationStatus.PENDING: "Pendiente",
        OperationStatus.RUNNING: "En curso",
        OperationStatus.COMPLETED: "Completada",
        OperationStatus.FAILED: "Fallida",
    }

    for status, label in expected_labels.items():
        job.operations[0].status = status
        operation = views._job_context(job)["operations"][0]
        assert operation["status"] == status.value
        assert operation["status_label"] == label


def test_failed_job_post_maps_retry_to_operation_input(monkeypatch) -> None:
    job = _job(JobStatus.FAILED)
    monkeypatch.setattr(views, "_get_job", lambda job_id: job)
    start_task = Mock(return_value="task-2")
    monkeypatch.setattr(views, "start_youtube_video_manager_task", start_task)
    request = RequestFactory().post(
        "/youtube-video-manager/jobs/19/",
        {"action": "retry"},
    )

    response = views.JobDetailView.as_view()(request, job_id=19)

    assert response.status_code == 302
    assert start_task.call_args.args == (RetryFailedJobInput(job_id=19),)


def test_running_job_detail_shows_recovery_warning(monkeypatch) -> None:
    monkeypatch.setattr(views, "_get_job", lambda job_id: _job(JobStatus.RUNNING))

    response = views.JobDetailView.as_view()(
        RequestFactory().get("/youtube-video-manager/jobs/19/"),
        job_id=19,
    )

    assert response.status_code == 200
    assert "puede repetir una operación".encode() in response.content


def test_running_job_post_maps_confirmed_recovery_to_application_input(
    monkeypatch,
) -> None:
    monkeypatch.setattr(views, "_get_job", lambda job_id: _job(JobStatus.RUNNING))
    start_task = Mock(return_value="task-3")
    monkeypatch.setattr(views, "start_youtube_video_manager_task", start_task)
    request = RequestFactory().post(
        "/youtube-video-manager/jobs/19/",
        {"action": "recover", "confirm": "on"},
    )

    response = views.JobDetailView.as_view()(request, job_id=19)

    assert response.status_code == 302
    assert start_task.call_args.args == (RecoverRunningJobInput(job_id=19),)


def test_failed_job_post_maps_confirmed_deletion_to_application_input(
    monkeypatch,
) -> None:
    monkeypatch.setattr(views, "_get_job", lambda job_id: _job(JobStatus.FAILED))
    start_task = Mock(return_value="task-4")
    monkeypatch.setattr(views, "start_youtube_video_manager_task", start_task)
    request = RequestFactory().post(
        "/youtube-video-manager/jobs/19/",
        {"action": "delete", "confirm": "on"},
    )

    response = views.JobDetailView.as_view()(request, job_id=19)

    assert response.status_code == 302
    assert start_task.call_args.args == (DeleteJobInput(job_id=19),)


def test_task_status_api_returns_localized_event_projection(monkeypatch) -> None:
    from interfaces.web.apps.youtube_video_manager_web.progress.job_progress import (
        YouTubeVideoManagerJobRegistry,
    )

    registry = YouTubeVideoManagerJobRegistry()
    task_id = registry.create_task("RetryFailedJobInput", job_id=19)
    registry.task_started(task_id)
    registry.record_event(
        task_id,
        "video_started",
        video_id="abc",
        title="Track title",
        index=1,
        total=2,
    )
    registry.record_event(
        task_id,
        "operation_completed",
        video_id="abc",
        operation_type="set_thumbnail",
    )
    monkeypatch.setattr(views, "job_registry", registry)

    response = views.TaskStatusView.as_view()(
        RequestFactory().get(f"/youtube-video-manager/tasks/{task_id}/status/"),
        task_id=task_id,
    )

    assert response.status_code == 200
    payload = json.loads(response.content)
    event = payload["events"][0]
    assert event["label"] == "Procesando vídeo 1/2"
    assert [
        (detail["label"], detail["value"])
        for detail in event["detail_items"]
    ] == [
        ("ID de YouTube", "abc"),
    ]
    operation = payload["events"][1]
    assert operation["label"] == "Operación: Miniatura · Completada"
    assert operation["detail_items"] == []
    assert payload["redirect_url"].endswith("/jobs/19/")


def test_task_progress_groups_operation_events_under_video(monkeypatch) -> None:
    from interfaces.web.apps.youtube_video_manager_web.progress.job_progress import (
        YouTubeVideoManagerJobRegistry,
    )

    registry = YouTubeVideoManagerJobRegistry()
    task_id = registry.create_task("StartCreatedJobInput", job_id=19)
    registry.record_event(
        task_id,
        "video_started",
        video_id="abc",
        title="Track title",
        index=1,
        total=1,
    )
    registry.record_event(
        task_id,
        "operation_completed",
        video_id="abc",
        operation_type="update_metadata",
    )
    monkeypatch.setattr(views, "job_registry", registry)

    response = views.TaskProgressView.as_view()(
        RequestFactory().get(f"/youtube-video-manager/tasks/{task_id}/"),
        task_id=task_id,
    )

    assert response.status_code == 200
    content = response.content.decode()
    assert "progress-video-card" in content
    assert "progress-video-operation-list" in content
    assert "Operación: Metadatos · Completada" in content
    assert content.index("Procesando vídeo") < content.index(
        "Operación: Metadatos · Completada"
    )
