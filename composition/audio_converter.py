from applications.audio_converter.processor import AudioConverterProcessor
from core.config_manager import ConfigManager
from services.media.audio.converter import AudioConverter
from services.system.process_runner import ProcessRunner


class AudioConverterProcessorFactory:
    """Builds the dependencies required by Audio Converter."""

    @staticmethod
    def create_processor(
        config: ConfigManager | None = None,
    ) -> AudioConverterProcessor:
        config = config or ConfigManager()
        return AudioConverterProcessor(
            audio_converter=AudioConverter(ProcessRunner()),
            config=config,
        )
