from dataclasses import asdict

from django.http import Http404, JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views import View

from applications.youtube_video_manager.input import (
    ContinuePendingJobInput,
    CreateJobInput,
    DeleteJobInput,
    GetJobInput,
    ListJobsInput,
    RecoverRunningJobInput,
    RetryFailedJobInput,
    StartCreatedJobInput,
    UpdateFailedThumbnailInput,
)
from composition.youtube_video_manager import YouTubeVideoManagerProcessorFactory
from core.config_manager import ConfigManager
from domain.youtube.job import Job, JobStatus
from domain.youtube.operation import OperationStatus, OperationType
from services.youtube.console import YouTubeConsole
from services.youtube.storage.session import SessionLocal

from .forms import (
    FailedJobActionForm,
    PublicationForm,
    RunningJobActionForm,
    publication_form_initial,
)
from .progress.job_progress import ActiveYouTubeVideoManagerTaskError
from .progress.job_runner import start_youtube_video_manager_task
from .progress.runtime import job_registry


_STATUS_LABELS = {
    JobStatus.CREATED: "Creado",
    JobStatus.PENDING: "Pendiente",
    JobStatus.RUNNING: "En ejecución",
    JobStatus.COMPLETED: "Completado",
    JobStatus.FAILED: "Fallido",
}
_OPERATION_LABELS = {
    OperationType.UPDATE_METADATA: "Metadatos",
    OperationType.SET_THUMBNAIL: "Miniatura",
    OperationType.ADD_TO_PLAYLIST: "Añadir a playlist",
}
_OPERATION_STATUS_LABELS = {
    OperationStatus.PENDING: "Pendiente",
    OperationStatus.RUNNING: "En curso",
    OperationStatus.COMPLETED: "Completada",
    OperationStatus.FAILED: "Fallida",
}
_EVENT_LABELS = {
    "job_created": "Trabajo creado",
    "created_job_starting": "Iniciando trabajo",
    "publication_updated": "Programación actualizada",
    "running_job_recovery_started": "Recuperando trabajo interrumpido",
    "job_deleted": "Trabajo eliminado",
    "existing_job_resuming": "Reanudando trabajo pendiente",
    "retrying_job": "Reintentando operación fallida",
    "videos_missing_from_uploads": "Faltan vídeos en la lista de subidas",
    "video_id_fallback_started": "Buscando IDs alternativos",
    "video_id_fallback_resolved": "Vídeos resueltos mediante IDs alternativos",
    "video_id_fallback_error": "Error al leer los IDs alternativos",
    "video_id_fallback_failed": "No se resolvieron todos los vídeos",
    "video_started": "Procesando vídeo",
    "operation_completed": "Operación completada",
    "operation_deferred": "Operación aplazada",
    "operation_attempt_failed": "Falló el intento de una operación",
    "job_failed_on_operation": "Trabajo fallido en una operación",
    "job_completed": "Trabajo completado",
    "job_quota_exceeded": "Cuota agotada; trabajo en pausa",
    "thumbnail_rate_limit_deferred": "Miniatura aplazada por límite de YouTube",
    "job_operations_deferred": "Operaciones aplazadas",
    "job_failed": "Trabajo fallido",
}
_EVENT_DETAIL_LABELS = {
    "job_id": "Trabajo",
    "job_name": "Nombre",
    "first_publish_at": "Primera publicación",
    "timezone": "Zona horaria",
    "interval_days": "Intervalo en días",
    "titles": "Títulos",
    "path": "Ruta",
    "message": "Mensaje",
    "video_id": "ID de YouTube",
    "title": "Vídeo",
    "index": "Número",
    "total": "Total",
    "operation_type": "Operación",
    "attempt": "Intento",
    "error": "Error",
    "reason": "Motivo",
    "count": "Cantidad",
}
_OPERATION_EVENT_LABELS = {
    OperationType.UPDATE_METADATA.value: "Metadatos",
    OperationType.SET_THUMBNAIL.value: "Miniatura",
    OperationType.ADD_TO_PLAYLIST.value: "Añadir a playlist",
}
_EVENT_DETAIL_CLASSES = {
    "video_id": "progress-event-value-id",
    "title": "progress-event-value-title",
    "index": "progress-event-value-index",
    "total": "progress-event-value-total",
    "operation_type": "progress-event-value-operation",
    "attempt": "progress-event-value-attempt",
    "error": "progress-event-value-error",
}
_OPERATION_EVENT_NAMES = {
    "operation_completed",
    "operation_deferred",
    "operation_attempt_failed",
    "job_failed_on_operation",
    "thumbnail_rate_limit_deferred",
}
_OPERATION_EVENT_STATUS_LABELS = {
    "operation_completed": "Completada",
    "operation_deferred": "Pendiente",
    "operation_attempt_failed": "Reintentando",
    "job_failed_on_operation": "Fallida",
    "thumbnail_rate_limit_deferred": "Pendiente",
}
_TASK_STATUS_LABELS = {
    "queued": "En espera",
    "running": "En curso",
    "completed": "Completada",
    "failed": "Fallida",
}
_TASK_ACTION_LABELS = {
    "CreateJobInput": "Crear trabajo desde el manifiesto",
    "StartCreatedJobInput": "Iniciar trabajo",
    "ContinuePendingJobInput": "Continuar trabajo pendiente",
    "RetryFailedJobInput": "Reintentar trabajo fallido",
    "UpdateFailedThumbnailInput": "Cambiar miniatura y reintentar",
    "RecoverRunningJobInput": "Recuperar trabajo interrumpido",
    "DeleteJobInput": "Eliminar trabajo",
}


def _event_payload(event, *, include_video_details: bool = True) -> dict:
    details = []
    for key, value in event.details.items():
        if value is None:
            continue
        if (
            not include_video_details
            and key in {"video_id", "title"}
        ) or (
            event.name in _OPERATION_EVENT_NAMES
            and key in {"video_id", "title", "operation_type"}
        ) or (
            event.name == "video_started"
            and key in {"title", "index", "total"}
        ):
            continue
        if isinstance(value, (tuple, list)):
            value = ", ".join(str(item) for item in value)
        if key == "operation_type":
            value = _OPERATION_EVENT_LABELS.get(str(value), str(value))
        elif key == "reason" and value == "quota_exceeded":
            value = "Cuota de API agotada"
        details.append(
            {
                "key": key,
                "label": _EVENT_DETAIL_LABELS.get(key, key.replace("_", " ")),
                "value": str(value),
                "value_class": _EVENT_DETAIL_CLASSES.get(
                    key,
                    "progress-event-value",
                ),
            }
        )
    if event.name in _OPERATION_EVENT_NAMES:
        operation_value = event.details.get("operation_type", "")
        operation_type = _OPERATION_EVENT_LABELS.get(
            str(operation_value),
            str(operation_value or "Operación"),
        )
        label = (
            f"Operación: {operation_type} · "
            f"{_OPERATION_EVENT_STATUS_LABELS[event.name]}"
        )
    elif event.name == "video_started":
        label = (
            f"Procesando vídeo {event.details.get('index', '?')}/"
            f"{event.details.get('total', '?')}"
        )
    else:
        label = _EVENT_LABELS.get(
            event.name,
            event.name.replace("_", " ").capitalize(),
        )

    return {
        **asdict(event),
        "label": label,
        "operation_type_label": (
            operation_type
            if event.name in _OPERATION_EVENT_NAMES
            else ""
        ),
        "operation_status_label": (
            _OPERATION_EVENT_STATUS_LABELS[event.name]
            if event.name in _OPERATION_EVENT_NAMES
            else ""
        ),
        "detail_items": details,
        "video_id": event.details.get("video_id"),
        "event_class": {
            "operation_completed": "progress-operation-card-success",
            "operation_deferred": "progress-operation-card-warning",
            "operation_attempt_failed": "progress-operation-card-error",
            "job_failed_on_operation": "progress-operation-card-error",
            "thumbnail_rate_limit_deferred": "progress-operation-card-warning",
        }.get(event.name, ""),
    }


def _group_task_events(events) -> list[dict]:
    grouped = []
    videos_by_id = {}
    for event in events:
        is_operation_event = (
            event.name in _OPERATION_EVENT_NAMES
            and event.details.get("video_id") is not None
        )
        if is_operation_event:
            parent = videos_by_id.get(event.details["video_id"])
            payload = _event_payload(event, include_video_details=False)
            if parent is not None:
                parent["operations"].append(payload)
                continue
            grouped.append(payload)
            continue

        payload = _event_payload(event)
        if event.name == "video_started":
            payload["operations"] = []
            videos_by_id[event.details.get("video_id")] = payload
        grouped.append(payload)
    return grouped


def _task_message(task) -> str:
    if task.status == "running" and task.events:
        return _event_payload(task.events[-1])["label"]
    return task.message


def _create_processor(session):
    return YouTubeVideoManagerProcessorFactory.create_processor(
        config=ConfigManager(),
        session=session,
        console=YouTubeConsole(),
    )


def _list_jobs() -> tuple[Job, ...]:
    session = SessionLocal()
    try:
        result = _create_processor(session).list_jobs(ListJobsInput())
        return result.jobs
    finally:
        session.close()


def _get_job(job_id: int) -> Job | None:
    session = SessionLocal()
    try:
        result = _create_processor(session).get_job(GetJobInput(job_id=job_id))
        return result.job
    finally:
        session.close()


def _job_context(job: Job) -> dict:
    operations = [
        {
            "title": operation.video.metadata.title,
            "video_id": operation.video.video_id,
            "type_label": _OPERATION_LABELS[operation.operation_type],
            "status": operation.status.value,
            "status_label": _OPERATION_STATUS_LABELS[operation.status],
        }
        for operation in job.operations
    ]
    failed_form = (
        FailedJobActionForm(job=job)
        if job.status is JobStatus.FAILED
        else None
    )
    running_form = (
        RunningJobActionForm()
        if job.status is JobStatus.RUNNING
        else None
    )
    publication_form = (
        PublicationForm(initial=publication_form_initial(job))
        if job.status is JobStatus.CREATED
        else None
    )
    return {
        "job": job,
        "status_label": _STATUS_LABELS[job.status],
        "operations": operations,
        "failed_form": failed_form,
        "running_form": running_form,
        "publication_form": publication_form,
        "has_failed_thumbnail": any(
            operation.status is OperationStatus.FAILED
            and operation.operation_type is OperationType.SET_THUMBNAIL
            for operation in job.operations
        ),
    }


def _job_list_rows(jobs: tuple[Job, ...]) -> list[dict]:
    return [
        {
            "job": job,
            "status_label": _STATUS_LABELS[job.status],
            "status_class": {
                JobStatus.CREATED: "status-badge-espera",
                JobStatus.PENDING: "status-badge-espera",
                JobStatus.RUNNING: "status-badge-proceso",
                JobStatus.COMPLETED: "status-badge-exito",
                JobStatus.FAILED: "status-badge-error",
            }[job.status],
            "operation_count": len(job.operations),
            "completed_count": sum(
                operation.status is OperationStatus.COMPLETED
                for operation in job.operations
            ),
            "failed_count": sum(
                operation.status is OperationStatus.FAILED
                for operation in job.operations
            ),
        }
        for job in jobs
    ]


class IndexView(View):
    template_name = "youtube_video_manager_web/index.html"

    def get(self, request, *args, **kwargs):
        try:
            jobs = _list_jobs()
            manifest_path = ConfigManager().youtube_video_manager_album_manifest_path
            page_error = ""
        except Exception as error:
            jobs = ()
            manifest_path = ""
            page_error = str(error)
        return render(
            request,
            self.template_name,
            {
                "jobs": _job_list_rows(jobs),
                "manifest_path": manifest_path,
                "page_error": page_error,
            },
        )

    def post(self, request, *args, **kwargs):
        try:
            manifest_path = ConfigManager().youtube_video_manager_album_manifest_path
            task_id = start_youtube_video_manager_task(
                CreateJobInput(manifest_path=manifest_path)
            )
        except ActiveYouTubeVideoManagerTaskError as error:
            return self._render_error(request, str(error))
        except Exception as error:
            return self._render_error(request, str(error))
        return redirect("youtube_video_manager:task_progress", task_id=task_id)

    def _render_error(self, request, message: str):
        try:
            jobs = _list_jobs()
            manifest_path = ConfigManager().youtube_video_manager_album_manifest_path
        except Exception:
            jobs = ()
            manifest_path = ""
        return render(
            request,
            self.template_name,
            {
                "jobs": _job_list_rows(jobs),
                "manifest_path": manifest_path,
                "page_error": message,
            },
            status=400,
        )


class JobDetailView(View):
    template_name = "youtube_video_manager_web/job_detail.html"

    def get(self, request, job_id, *args, **kwargs):
        job = _get_job(job_id)
        if job is None:
            raise Http404("No existe un trabajo con ese identificador.")
        return self._render_job(request, job)

    def post(self, request, job_id, *args, **kwargs):
        job = _get_job(job_id)
        if job is None:
            raise Http404("No existe un trabajo con ese identificador.")

        action = request.POST.get("action", "")
        try:
            input_data, form = self._build_action_input(request, job, action)
            if input_data is None:
                return self._render_job(request, job, form=form, status=400)
            task_id = start_youtube_video_manager_task(input_data)
        except ActiveYouTubeVideoManagerTaskError as error:
            return self._render_job(request, job, page_error=str(error), status=400)
        except Exception as error:
            return self._render_job(request, job, page_error=str(error), status=400)
        return redirect("youtube_video_manager:task_progress", task_id=task_id)

    @staticmethod
    def _build_action_input(request, job: Job, action: str):
        if job.status is JobStatus.CREATED and action == "start":
            form = PublicationForm(request.POST)
            if not form.is_valid():
                return None, form
            return (
                StartCreatedJobInput(
                    job_id=job.id,
                    publication=form.cleaned_data["publication"],
                ),
                None,
            )

        if job.status is JobStatus.PENDING and action == "continue":
            return ContinuePendingJobInput(job_id=job.id), None

        if job.status is JobStatus.FAILED:
            form = FailedJobActionForm(request.POST, job=job)
            if not form.is_valid():
                return None, form
            action = form.cleaned_data["action"]
            if action == "retry":
                return RetryFailedJobInput(job_id=job.id), None
            if action == "update_thumbnail":
                return (
                    UpdateFailedThumbnailInput(
                        job_id=job.id,
                        thumbnail_path=form.cleaned_data["thumbnail_path"],
                    ),
                    None,
                )
            if action == "delete":
                return DeleteJobInput(job_id=job.id), None

        if job.status is JobStatus.RUNNING:
            form = RunningJobActionForm(request.POST)
            if not form.is_valid():
                return None, form
            if form.cleaned_data["action"] == "recover":
                return RecoverRunningJobInput(job_id=job.id), None
            if form.cleaned_data["action"] == "delete":
                return DeleteJobInput(job_id=job.id), None

        return None, None

    def _render_job(
        self,
        request,
        job: Job,
        *,
        page_error: str = "",
        status: int = 200,
        form=None,
    ):
        context = _job_context(job)
        context["page_error"] = page_error
        if form is not None:
            context["form_error_messages"] = [
                message
                for messages in form.errors.values()
                for message in messages
            ]
            if job.status is JobStatus.CREATED:
                context["publication_form"] = form
            elif job.status is JobStatus.FAILED:
                context["failed_form"] = form
            elif job.status is JobStatus.RUNNING:
                context["running_form"] = form
        if request.method == "POST" and not page_error:
            context["page_error"] = "La acción enviada no es válida para el estado actual."
        return render(request, self.template_name, context, status=status)


class TaskProgressView(View):
    template_name = "youtube_video_manager_web/task_progress.html"

    def get(self, request, task_id, *args, **kwargs):
        task = job_registry.get_task(task_id)
        if task is None:
            raise Http404("No existe esa operación web.")
        return render(
            request,
            self.template_name,
            {
                "task": task,
                "status_label": _TASK_STATUS_LABELS.get(task.status, task.status),
                "action_label": _TASK_ACTION_LABELS.get(task.action, task.action),
                "task_message": _task_message(task),
                "status_url": reverse(
                    "youtube_video_manager:task_status",
                    kwargs={"task_id": task_id},
                ),
                "index_url": reverse("youtube_video_manager:index"),
                "job_url": (
                    reverse(
                        "youtube_video_manager:job_detail",
                        kwargs={"job_id": task.job_id},
                    )
                    if task.job_id is not None
                    else ""
                ),
                "events": _group_task_events(task.events),
            },
        )


class TaskStatusView(View):
    def get(self, request, task_id, *args, **kwargs):
        task = job_registry.get_task(task_id)
        if task is None:
            raise Http404("No existe esa operación web.")
        return JsonResponse(
            {
                "task_id": task.task_id,
                "action": task.action,
                "action_label": _TASK_ACTION_LABELS.get(task.action, task.action),
                "status": task.status,
                "status_label": _TASK_STATUS_LABELS.get(task.status, task.status),
                "message": _task_message(task),
                "job_id": task.job_id,
                "error_message": task.error_message,
                "updated_at": task.updated_at,
                "events": [_event_payload(event) for event in task.events],
                "redirect_url": (
                    reverse(
                        "youtube_video_manager:job_detail",
                        kwargs={"job_id": task.job_id},
                    )
                    if task.job_id is not None
                    else reverse("youtube_video_manager:index")
                ),
            }
        )
