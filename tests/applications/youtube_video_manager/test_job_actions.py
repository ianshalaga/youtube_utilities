from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import Mock

import pytest

from applications.youtube_video_manager.input import (
    CreateJobInput,
    DeleteJobInput,
    RecoverRunningJobInput,
    RetryFailedJobInput,
    StartCreatedJobInput,
    UpdateFailedThumbnailInput,
)
from domain.youtube.job import Job, JobStatus
from domain.youtube.job_repository import JobRepository
from domain.youtube.operation import Operation, OperationStatus, OperationType
from domain.youtube.publication_settings import PublicationSettings
from domain.youtube.video import Video, VideoType
from domain.youtube.video_metadata import VideoMetadata
from applications.youtube_video_manager.processor import (
    YouTubeVideoManagerProcessor,
)
from services.youtube.album_builder import AlbumBuilder
from services.youtube.album_manifest.yaml_reader import YamlReader
from services.youtube.console import YouTubeConsole
from services.youtube.planner import Planner
from services.youtube.updater import Updater
from services.youtube.video_id_overrides_reader import VideoIdOverridesReader
from services.youtube.youtube_discovery import YouTubeDiscovery


def create_processor():
    repository = Mock(spec=JobRepository)
    updater = Mock(spec=Updater)
    console = Mock(spec=YouTubeConsole)
    processor = YouTubeVideoManagerProcessor(
        manifest_reader=Mock(spec=YamlReader),
        youtube_discovery=Mock(spec=YouTubeDiscovery),
        album_builder=Mock(spec=AlbumBuilder),
        planner=Mock(spec=Planner),
        updater=updater,
        job_repository=repository,
        console=console,
        video_id_overrides_reader=Mock(spec=VideoIdOverridesReader),
        video_id_overrides_path=Path("config/youtube/ids.yaml"),
    )
    return processor, repository, updater, console


def create_job(
    status: JobStatus = JobStatus.CREATED,
    operation_status: OperationStatus = OperationStatus.PENDING,
) -> Job:
    metadata = VideoMetadata(
        title="Video title",
        description="Description",
        tags=["tag"],
        playlists=[],
        game="Game",
        made_for_kids=False,
        contains_synthetic_media=False,
        publish_at=datetime(2026, 1, 1, 18, 0, tzinfo=timezone.utc),
        thumbnail=None,
    )
    video = Video(
        video_id="video-1",
        position=1,
        video_type=VideoType.SONG,
        metadata=metadata,
    )
    operation = Operation(
        video=video,
        operation_type=OperationType.UPDATE_METADATA,
        data=metadata,
    )
    if operation_status in {OperationStatus.RUNNING, OperationStatus.FAILED}:
        operation.start()
    if operation_status is OperationStatus.FAILED:
        operation.fail()
    elif operation_status is OperationStatus.COMPLETED:
        operation.complete()

    publication = PublicationSettings(
        first_publish_at=datetime(2026, 1, 1, 18, 0),
        timezone="UTC",
        interval_days=1,
    )
    return Job(
        [operation],
        publication=publication,
        job_id=15,
        status=status,
        name="Test Album",
    )


def test_create_and_save_job_persists_and_reports_success(monkeypatch):
    processor, repository, _, console = create_processor()
    job = create_job()
    create = Mock(return_value=job)
    monkeypatch.setattr(processor, "_create_job", create)

    result = processor.create_and_save_job(
        CreateJobInput(manifest_path=Path("manifest.yaml"))
    )

    assert result.job is job
    create.assert_called_once_with(Path("manifest.yaml"))
    repository.save.assert_called_once_with(job)
    console.job_created.assert_called_once_with(job)


def test_create_and_save_job_propagates_failure(monkeypatch):
    processor, repository, _, console = create_processor()
    error = ValueError("Invalid manifest")
    create = Mock(side_effect=error)
    monkeypatch.setattr(processor, "_create_job", create)

    with pytest.raises(ValueError, match="Invalid manifest"):
        processor.create_and_save_job(
            CreateJobInput(manifest_path=Path("manifest.yaml"))
        )

    repository.save.assert_not_called()
    console.job_creation_failed.assert_not_called()


def test_start_created_job_recalculates_schedule_before_updating():
    processor, repository, updater, _ = create_processor()
    job = create_job()
    repository.find_by_id.return_value = job
    publication = PublicationSettings(
        first_publish_at=datetime(2026, 5, 20, 10, 30),
        timezone="Europe/Paris",
        interval_days=4,
    )

    result = processor.start_created_job(
        StartCreatedJobInput(job_id=15, publication=publication)
    )

    assert result.job is job
    assert job.publication is publication
    assert job.operations[0].data.publish_at.isoformat() == (
        "2026-05-20T10:30:00+02:00"
    )
    repository.save.assert_called_once_with(job)
    updater.update.assert_called_once_with(job)


def test_retry_failed_job_retries_only_from_failed_operation():
    processor, repository, updater, _ = create_processor()
    job = create_job(JobStatus.FAILED, OperationStatus.FAILED)
    repository.find_by_id.return_value = job

    result = processor.retry_failed_job(RetryFailedJobInput(job_id=15))

    assert result.job is job
    assert job.status is JobStatus.PENDING
    assert job.operations[0].status is OperationStatus.PENDING
    updater.update.assert_called_once_with(job)


def test_update_failed_thumbnail_path_and_retry():
    processor, repository, updater, console = create_processor()
    template = create_job()
    thumbnail_operation = Operation(
        video=template.operations[0].video,
        operation_type=OperationType.SET_THUMBNAIL,
        data=Path("old-thumbnail.jpg"),
    )
    thumbnail_operation.start()
    thumbnail_operation.fail()
    job = Job(
        [thumbnail_operation],
        job_id=16,
        status=JobStatus.FAILED,
        name="Failed thumbnail",
    )
    new_path = Path("new-thumbnail.jpg")

    repository.find_by_id.return_value = job
    result = processor.update_failed_thumbnail_and_retry(
        UpdateFailedThumbnailInput(job_id=16, thumbnail_path=new_path)
    )

    assert result.job is job
    assert job.status is JobStatus.PENDING
    assert thumbnail_operation.status is OperationStatus.PENDING
    assert thumbnail_operation.data == new_path
    console.retrying_job.assert_called_once_with()
    updater.update.assert_called_once_with(job)
    repository.save.assert_not_called()


def test_recover_running_job_resets_interrupted_operation_and_saves_pending():
    processor, repository, updater, _ = create_processor()
    job = create_job(JobStatus.RUNNING, OperationStatus.RUNNING)
    repository.find_by_id.return_value = job

    result = processor.recover_running_job(RecoverRunningJobInput(job_id=15))

    assert result.job is job
    assert job.status is JobStatus.PENDING
    assert job.operations[0].status is OperationStatus.PENDING
    repository.save.assert_called_once_with(job)
    updater.update.assert_called_once_with(job)


def test_delete_job_delegates_to_repository_and_reports_result():
    processor, repository, _, console = create_processor()
    job = create_job(JobStatus.FAILED, OperationStatus.FAILED)
    repository.find_by_id.return_value = job

    result = processor.delete_job(DeleteJobInput(job_id=15))

    assert result.job is job
    repository.delete.assert_called_once_with(job)
    console.job_deleted.assert_called_once_with(job)
