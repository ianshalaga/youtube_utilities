from applications.audio_converter.input import AudioConverterInput
from applications.audio_converter.output import AudioConverterResult
from core.config_manager import ConfigManager
from services.media.audio.converter import AudioConverter


class AudioConverterProcessor:
    """Coordinates conversion of a user selected audio file."""

    def __init__(
        self,
        audio_converter: AudioConverter,
        config: ConfigManager,
    ) -> None:
        self._audio_converter = audio_converter
        self._config = config

    def process(self, input_data: AudioConverterInput) -> AudioConverterResult:
        source_path = input_data.source_path
        if not source_path.is_file():
            raise FileNotFoundError(source_path)
        if source_path.suffix.casefold().lstrip(".") not in {
            extension.casefold().strip().lstrip(".")
            for extension in self._config.audio_supported_extensions
        }:
            raise ValueError(f"Formato de audio no compatible: {source_path.suffix}")

        output_dir = input_data.output_dir
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / (
            f"{source_path.stem}.{self._config.audio_target_container}"
        )
        if output_path.resolve() == source_path.resolve():
            raise ValueError("El archivo de salida no puede sobrescribir el original.")

        temporary_path = self._audio_converter.convert(source_path, output_dir)
        try:
            temporary_path.replace(output_path)
        except OSError:
            temporary_path.unlink(missing_ok=True)
            raise
        return AudioConverterResult(source_path, output_path)
