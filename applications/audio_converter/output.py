from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AudioConverterResult:
    """Source and generated audio file for one conversion."""

    source_path: Path
    output_path: Path
