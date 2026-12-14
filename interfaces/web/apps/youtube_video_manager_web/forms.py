from pathlib import Path
from zoneinfo import available_timezones

from django import forms

from domain.youtube.job import Job
from domain.youtube.operation import OperationStatus, OperationType
from domain.youtube.publication_settings import PublicationSettings


TIMEZONE_CHOICES = [(name, name) for name in sorted(available_timezones())]


class PublicationForm(forms.Form):
    first_publish_at = forms.DateTimeField(
        label="Primera publicación",
        input_formats=["%Y-%m-%dT%H:%M"],
        widget=forms.DateTimeInput(
            attrs={"type": "datetime-local"},
            format="%Y-%m-%dT%H:%M",
        ),
    )
    timezone = forms.ChoiceField(
        label="Zona horaria",
        choices=TIMEZONE_CHOICES,
    )
    interval_days = forms.IntegerField(
        label="Intervalo entre publicaciones (días)",
        min_value=1,
    )

    def clean(self):
        cleaned_data = super().clean()
        if not all(
            field in cleaned_data
            for field in ("first_publish_at", "timezone", "interval_days")
        ):
            return cleaned_data

        try:
            cleaned_data["publication"] = PublicationSettings(
                first_publish_at=cleaned_data["first_publish_at"].replace(
                    tzinfo=None
                ),
                timezone=cleaned_data["timezone"],
                interval_days=cleaned_data["interval_days"],
            )
        except (TypeError, ValueError) as error:
            self.add_error(None, str(error))
        return cleaned_data


class FailedJobActionForm(forms.Form):
    action = forms.ChoiceField(widget=forms.HiddenInput)
    thumbnail_path = forms.CharField(
        label="Ruta del nuevo archivo de miniatura",
        required=False,
        max_length=1024,
    )
    confirm = forms.BooleanField(
        label="Confirmo que quiero eliminar este trabajo",
        required=False,
    )

    def __init__(self, *args, job: Job, **kwargs) -> None:
        self.job = job
        choices = [("retry", "Reintentar")]
        if any(
            operation.status is OperationStatus.FAILED
            and operation.operation_type is OperationType.SET_THUMBNAIL
            for operation in job.operations
        ):
            choices.append(("update_thumbnail", "Cambiar miniatura y reintentar"))
        choices.append(("delete", "Eliminar"))
        super().__init__(*args, **kwargs)
        self.fields["action"].choices = choices

    def clean(self):
        cleaned_data = super().clean()
        action = cleaned_data.get("action")
        if action == "update_thumbnail":
            value = cleaned_data.get("thumbnail_path", "").strip()
            path = Path(value).expanduser()
            if not value:
                self.add_error("thumbnail_path", "Indica la ruta de la miniatura.")
            elif not path.is_file():
                self.add_error(
                    "thumbnail_path",
                    "No se encontró un archivo en esa ruta.",
                )
            else:
                cleaned_data["thumbnail_path"] = path
        elif action == "delete" and not cleaned_data.get("confirm"):
            self.add_error("confirm", "Confirma la eliminación del trabajo.")
        return cleaned_data


class RunningJobActionForm(forms.Form):
    action = forms.ChoiceField(
        choices=(("recover", "Recuperar"), ("delete", "Eliminar")),
        widget=forms.HiddenInput,
    )
    confirm = forms.BooleanField(
        label="Confirmo que he revisado el aviso y deseo continuar",
        required=True,
    )


def publication_form_initial(job: Job) -> dict:
    publication = job.publication
    if publication is None:
        return {}
    return {
        "first_publish_at": publication.first_publish_at.strftime(
            "%Y-%m-%dT%H:%M"
        ),
        "timezone": publication.timezone.key,
        "interval_days": publication.interval_days,
    }
