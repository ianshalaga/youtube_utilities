from datetime import datetime
from types import SimpleNamespace

from domain.youtube.job import JobStatus
from domain.youtube.operation import OperationStatus, OperationType
from interfaces.web.apps.youtube_video_manager_web.forms import (
    FailedJobActionForm,
    PublicationForm,
    RunningJobActionForm,
)


def test_publication_form_builds_application_publication_settings() -> None:
    form = PublicationForm(
        {
            "first_publish_at": "2026-12-20T18:30",
            "timezone": "Europe/Paris",
            "interval_days": "4",
        }
    )

    assert form.is_valid(), form.errors
    publication = form.cleaned_data["publication"]
    assert publication.first_publish_at == datetime(
        2026,
        12,
        20,
        18,
        30,
        tzinfo=publication.timezone,
    )
    assert publication.interval_days == 4


def test_failed_job_form_only_offers_thumbnail_update_when_relevant(
    tmp_path,
) -> None:
    operation = SimpleNamespace(
        status=OperationStatus.FAILED,
        operation_type=OperationType.SET_THUMBNAIL,
    )
    job = SimpleNamespace(operations=(operation,))
    thumbnail = tmp_path / "thumbnail.jpg"
    thumbnail.touch()

    form = FailedJobActionForm(
        {
            "action": "update_thumbnail",
            "thumbnail_path": str(thumbnail),
        },
        job=job,
    )

    assert form.is_valid(), form.errors
    assert form.cleaned_data["thumbnail_path"] == thumbnail
    assert ("update_thumbnail", "Cambiar miniatura y reintentar") in (
        form.fields["action"].choices
    )


def test_delete_and_recovery_forms_require_explicit_confirmation() -> None:
    delete_form = FailedJobActionForm(
        {"action": "delete"},
        job=SimpleNamespace(operations=()),
    )
    recovery_form = RunningJobActionForm(
        {"action": "recover", "confirm": "on"}
    )

    assert not delete_form.is_valid()
    assert "confirm" in delete_form.errors
    assert recovery_form.is_valid(), recovery_form.errors
