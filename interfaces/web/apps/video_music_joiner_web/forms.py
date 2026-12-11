from pathlib import Path

from django import forms


class VideoMusicJoinerForm(forms.Form):
    audios_dir = forms.CharField(label="🎶 Directorio de audios", max_length=1024, strip=True)
    video_path = forms.CharField(label="🎞️ Vídeo base", max_length=1024, strip=True)
    output_dir = forms.CharField(
        label="📁 Directorio para vídeos generados", max_length=1024, strip=True,
        help_text="Puede ser una ruta absoluta o relativa al directorio de audios.",
    )
    max_items_per_dir = forms.IntegerField(label="#️⃣ Límite de vídeos por directorio", min_value=1)
    joiner_max_items_per_dir = forms.IntegerField(
        label="#️⃣ Límite de partes en paralelo", min_value=1,
    )
    joiner_output_dir = forms.CharField(
        label="📁 Directorio de salida de la compilación", max_length=1024, strip=True,
        help_text="Puede ser una ruta absoluta o relativa al directorio de vídeos generados.",
    )
    video_name = forms.CharField(label="🏷️ Nombre de la compilación", max_length=255, strip=True)

    def clean_audios_dir(self) -> str:
        path = Path(self.cleaned_data["audios_dir"])
        if not path.is_dir():
            raise forms.ValidationError("El directorio de audios no existe o no es un directorio.")
        return path.as_posix()

    def clean_video_path(self) -> str:
        path = Path(self.cleaned_data["video_path"])
        if not path.is_file():
            raise forms.ValidationError("El vídeo base no existe o no es un archivo.")
        return path.as_posix()

    def clean_output_dir(self) -> str:
        return Path(self.cleaned_data["output_dir"]).as_posix()

    def clean_joiner_output_dir(self) -> str:
        return Path(self.cleaned_data["joiner_output_dir"]).as_posix()

    def clean_video_name(self) -> str:
        value = self.cleaned_data["video_name"]
        if Path(value).name != value or any(char in value for char in '<>:"/\\|?*'):
            raise forms.ValidationError("Usa un nombre de archivo sin caracteres reservados.")
        return value
