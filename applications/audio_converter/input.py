from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AudioConverterInput:
    """Values required to convert one audio file."""

    source_path: Path
    output_dir: Path
