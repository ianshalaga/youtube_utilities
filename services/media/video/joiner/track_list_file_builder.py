from pathlib import Path
from typing import Iterable

from services.media.video.joiner.timestamp_name_formatter import (
    TimestampNameFormatter,
)


class TrackListFileBuilder:
    """Build a plain-text list of timestamp names and the compilation name."""

    def __init__(self) -> None:
        self._name_formatter = TimestampNameFormatter()

    def build(
        self,
        *,
        track_names: Iterable[str],
        compilation_name: str,
        output_path: Path,
    ) -> None:
        """Write track names in order, followed by the formatted compilation."""
        lines = [
            *track_names,
            self._name_formatter.format_name(compilation_name),
        ]
        output_path.write_text("\n".join(lines), encoding="utf-8")
