"""
NOTAS DE IMPLEMENTACIÓN (uso personal)

- Los timestamps se generan acumulando duraciones en orden.
- El tiempo siempre comienza en 00:00:00 por cada archivo.
- La duración se obtiene vía MediaProvider.
- El nombre del video se toma desde Path.stem.
- El padding numérico se calcula dinámicamente.
- El archivo resultante es compatible con timestamps de YouTube.
"""

from pathlib import Path
from typing import Iterable

from services.media.media_provider import MediaProvider
from core.time_utils import seconds_to_youtube_timestamp
from services.media.video.joiner.timestamp_name_formatter import (
    TimestampNameFormatter,
)


class TimestampFileBuilder:
    """
    Construye un archivo de texto con timestamps para YouTube
    a partir de una lista ordenada de videos.
    """

    def __init__(self, media_provider: MediaProvider):
        self.media_provider = media_provider
        self._name_formatter = TimestampNameFormatter()

    def build(
        self,
        *,
        videos: Iterable[Path],
        output_path: Path,
        prefix: str = "",
        secuence: bool = True,
        extra_description: str | None = None,
    ) -> tuple[str, ...]:
        """
        Genera un archivo de timestamps.

        Args:
            videos:
                Lista ordenada de videos (incluye end screen si aplica).
            output_path:
                Ruta del archivo .txt a generar.
            prefix:
                Texto a anteponer a cada línea (opcional).
            extra_description:
                Texto adicional al final del archivo.

        Returns:
            Nombres que aparecen en las líneas de timestamps, en el mismo
            orden y con la numeración configurada.
        """
        videos = list(videos)

        if not videos:
            raise ValueError("No hay videos para generar timestamps.")

        durations = [
            self.media_provider.duration(video)
            for video in videos
        ]

        total_duration = sum(durations)
        use_hours = total_duration >= 3600

        lines: list[str] = []
        names: list[str] = []

        current_time = 0.0
        padding = len(str(len(videos)))

        for index, (video, duration) in enumerate(zip(videos, durations), start=1):
            timestamp = seconds_to_youtube_timestamp(
                current_time, use_hours=use_hours)

            number = f"{index:0{padding}d}"
            name = self._name_formatter.format_name(video.stem)

            if secuence:
                display_name = f"{prefix}{number} {name}".strip()
            else:
                display_name = name

            names.append(display_name)
            lines.append(f"{timestamp} {display_name}".strip())

            current_time += duration

        # Separación visual antes del texto adicional
        if extra_description:
            lines.append("")
            lines.append(extra_description.strip())

        output_path.write_text(
            "\n".join(lines),
            encoding="utf-8"
        )
        return tuple(names)
