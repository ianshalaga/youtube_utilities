from datetime import datetime
from pathlib import Path
from zoneinfo import available_timezones

from django import forms

from features.file_browser.services import FileBrowserService


MONTH_CHOICES = [
    ("", "Mes"),
    ("1", "Enero"),
    ("2", "Febrero"),
    ("3", "Marzo"),
    ("4", "Abril"),
    ("5", "Mayo"),
    ("6", "Junio"),
    ("7", "Julio"),
    ("8", "Agosto"),
    ("9", "Septiembre"),
    ("10", "Octubre"),
    ("11", "Noviembre"),
    ("12", "Diciembre"),
]

TIMEZONE_CHOICES = [("", "Selecciona una zona horaria")]
TIMEZONE_CHOICES.extend((name, name) for name in sorted(available_timezones()))


class ManifestBuilderForm(forms.Form):
    album = forms.CharField(
        label="Álbum",
        max_length=255,
        strip=True,
    )
    name_prefix = forms.CharField(
        label="Prefijo de nombres de vídeo",
        max_length=255,
        strip=True,
    )
    videos = forms.CharField(
        label="Vídeos",
        required=False,
        strip=False,
        widget=forms.Textarea(attrs={"rows": 12}),
        help_text=(
            "Escribe un vídeo por línea. Los títulos numerados se conservan "
            "en ese orden; deja la compilación final en la última línea."
        ),
    )
    description = forms.CharField(
        label="Descripción",
        max_length=5000,
        required=False,
        strip=False,
        widget=forms.Textarea(attrs={"rows": 12}),
    )
    thumbnail = forms.CharField(
        label="Miniatura",
        max_length=1024,
        required=False,
        strip=True,
    )
    first_publish_day = forms.IntegerField(
        label="Día",
        min_value=1,
        max_value=31,
        widget=forms.NumberInput(attrs={"min": 1, "max": 31}),
    )
    first_publish_month = forms.ChoiceField(
        label="Mes",
        choices=MONTH_CHOICES,
    )
    first_publish_year = forms.IntegerField(
        label="Año",
        min_value=1,
        max_value=9999,
        widget=forms.NumberInput(attrs={"min": 1, "max": 9999}),
    )
    first_publish_hour = forms.IntegerField(
        label="Hora",
        min_value=0,
        max_value=23,
        widget=forms.NumberInput(attrs={"min": 0, "max": 23}),
    )
    timezone = forms.ChoiceField(
        label="Zona horaria",
        choices=TIMEZONE_CHOICES,
    )
    interval_days = forms.IntegerField(
        label="Intervalo entre publicaciones (días)",
        min_value=1,
        widget=forms.NumberInput(attrs={"min": 1, "step": 1}),
    )

    def clean_videos(self) -> tuple[str, ...]:
        return tuple(
            line.strip()
            for line in self.cleaned_data["videos"].splitlines()
            if line.strip()
        )

    def clean_thumbnail(self) -> Path | None:
        value = self.cleaned_data["thumbnail"]
        if not value:
            return None

        path = Path(value)
        if path.suffix.casefold() not in FileBrowserService.IMAGE_EXTENSIONS:
            raise forms.ValidationError(
                "La miniatura debe tener un formato de imagen compatible."
            )

        return path

    def clean(self):
        cleaned_data = super().clean()
        values = (
            self.data.getlist("playlists")
            if hasattr(self.data, "getlist")
            else self.data.get("playlists", [])
        )
        if isinstance(values, str):
            values = [values]
        playlists = tuple(value.strip() for value in values if value.strip())
        cleaned_data["playlists"] = playlists

        if len(playlists) != len(set(playlists)):
            self.add_error(None, "No se pueden repetir identificadores de playlist.")

        date_fields = (
            "first_publish_day",
            "first_publish_month",
            "first_publish_year",
            "first_publish_hour",
        )
        if all(name in cleaned_data for name in date_fields):
            try:
                cleaned_data["first_publish_at"] = datetime(
                    year=cleaned_data["first_publish_year"],
                    month=int(cleaned_data["first_publish_month"]),
                    day=cleaned_data["first_publish_day"],
                    hour=cleaned_data["first_publish_hour"],
                    minute=0,
                    second=0,
                )
            except ValueError:
                self.add_error(
                    "first_publish_day",
                    "La fecha indicada no existe en el calendario.",
                )

        return cleaned_data
