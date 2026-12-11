from pathlib import Path

from django import forms


class VideoJoinerForm(forms.Form):
    videos_dir = forms.CharField(label="🎞️ Directorio de vídeos", max_length=1024, strip=True)
    video_name = forms.CharField(label="🏷️ Nombre de la compilación", max_length=255, strip=True)
    output_dir = forms.CharField(label="📁 Directorio de salida", max_length=1024, strip=True)
    max_items_per_dir = forms.IntegerField(
        label="#️⃣ Límite de partes en paralelo",
        min_value=1,
    )
    target_duration = forms.IntegerField(
        label="⏱️ Duración objetivo (segundos)", min_value=1, required=False,
        help_text="Déjalo vacío para crear una sola compilación sin particionar.",
    )
    end_screens_dir = forms.CharField(
        label="🖼️ Directorio de pantallas finales", max_length=1024,
        strip=True, required=False,
    )
    random_end_screen = forms.BooleanField(
        label="Elegir aleatoriamente la pantalla final", required=False,
    )
    timestamps_secuence = forms.BooleanField(
        label="Añadir secuencia a las marcas de tiempo", required=False,
    )
    timestamps_prefix = forms.CharField(
        label="📝 Prefijo de las marcas de tiempo", max_length=255,
        strip=False, required=False,
    )
    extra_description = forms.CharField(
        label="Descripción adicional", required=False,
        widget=forms.Textarea(attrs={"rows": 3}), strip=False,
    )

    def clean_videos_dir(self) -> str:
        path = Path(self.cleaned_data["videos_dir"])
        if not path.is_dir():
            raise forms.ValidationError("El directorio de vídeos no existe o no es un directorio.")
        return path.as_posix()

    def clean_output_dir(self) -> str:
        return Path(self.cleaned_data["output_dir"]).as_posix()

    def clean_end_screens_dir(self) -> str:
        value = self.cleaned_data["end_screens_dir"]
        if not value:
            return ""
        path = Path(value)
        if not path.is_dir():
            raise forms.ValidationError("El directorio de pantallas finales no existe.")
        return path.as_posix()

    def clean_video_name(self) -> str:
        value = self.cleaned_data["video_name"]
        if Path(value).name != value or any(char in value for char in '<>:"/\\|?*'):
            raise forms.ValidationError("Usa un nombre de archivo sin caracteres reservados.")
        return value
