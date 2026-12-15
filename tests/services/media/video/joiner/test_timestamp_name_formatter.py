from pathlib import Path
from unittest.mock import Mock

import pytest

from services.media.video.joiner.timestamp_file_builder import (
    TimestampFileBuilder,
)
from services.media.video.joiner.timestamp_name_formatter import (
    TimestampNameFormatter,
)


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("01 Orrery (Distant Memory)", "01 Orrery | Distant Memory"),
        ("02 Track Name", "02 Track Name"),
        ("Track (Live) Version", "Track (Live) Version"),
        ("Track ()", "Track ()"),
        ("Track (  Distant Memory  )", "Track | Distant Memory"),
    ],
)
def test_timestamp_name_formatter_applies_only_matching_rules(
    name: str,
    expected: str,
) -> None:
    assert TimestampNameFormatter().format_name(name) == expected


def test_timestamp_file_builder_writes_formatted_stem_without_changing_source(
    tmp_path: Path,
) -> None:
    source = tmp_path / "01 Orrery (Distant Memory).mkv"
    output = tmp_path / "timestamps.txt"
    source.touch()
    media_provider = Mock()
    media_provider.duration.return_value = 75
    builder = TimestampFileBuilder(media_provider)

    builder.build(
        videos=[source],
        output_path=output,
        secuence=False,
    )

    assert output.read_text(encoding="utf-8") == (
        "00:00 01 Orrery | Distant Memory"
    )
    assert source.name == "01 Orrery (Distant Memory).mkv"
