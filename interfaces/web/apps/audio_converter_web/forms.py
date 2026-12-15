from pathlib import Path

from django import forms

from core.config_manager import ConfigManager


class AudioConverterForm(forms.Form):
    source_path = forms.CharField(label="Archivo de audio", max_length=1024)
    output_dir = forms.CharField(label="Directorio de salida", max_length=1024)

    def clean_source_path(self) -> Path:
        path = Path(self.cleaned_data["source_path"].strip())
        if not path.is_file():
            raise forms.ValidationError("Selecciona un archivo de audio existente.")
        supported = {
            extension.casefold().strip().lstrip(".")
            for extension in ConfigManager().audio_supported_extensions
        }
        if path.suffix.casefold().lstrip(".") not in supported:
            raise forms.ValidationError("El formato del archivo no es compatible.")
        return path

    def clean_output_dir(self) -> Path:
        value = self.cleaned_data["output_dir"].strip()
        if not value:
            raise forms.ValidationError("Indica un directorio de salida.")
        return Path(value)
