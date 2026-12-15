import re


class TimestampNameFormatter:
    """Apply the ordered filename rules used in YouTube timestamp text."""

    _RULES = (
        (re.compile(r"\s+-\s+"), " | "),
        (re.compile(r"\s+\(\s*(\S(?:[^()]*\S)?)\s*\)$"), r" | \1"),
    )

    def format_name(self, name: str) -> str:
        """Format a filename stem, leaving nonmatching names unchanged.

        Add future formatting cases to ``_RULES`` in the order they should run.
        Each rule is a compiled regular expression and a replacement string.
        """
        for pattern, replacement in self._RULES:
            name = pattern.sub(replacement, name)
        return name
