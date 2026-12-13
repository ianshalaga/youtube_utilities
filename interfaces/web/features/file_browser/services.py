import os
from pathlib import Path
from typing import Literal


EntryType = Literal["directory", "file", "image"]


class FileBrowserError(Exception):
    """Base exception for file browser errors."""


class InvalidPathError(FileBrowserError):
    """Raised when a path does not exist or is invalid."""


class PermissionDeniedError(FileBrowserError):
    """Raised when a path cannot be accessed due to permissions."""


class FileBrowserService:
    """Explore the filesystem accessible to the current process."""

    IMAGE_EXTENSIONS = frozenset(
        {
            ".avif", ".bmp", ".gif", ".heic", ".ico", ".jpeg", ".jpg",
            ".png", ".svg", ".tif", ".tiff", ".webp",
        }
    )

    def list_drives(self) -> list[dict[str, str]]:
        """
        Return available Windows drives.

        On non-Windows systems, return the filesystem root.
        """
        if os.name == "nt":
            import string

            drives = []

            for letter in string.ascii_uppercase:
                drive = Path(f"{letter}:/")

                if drive.exists():
                    volume_label = self._get_volume_label(drive)
                    display_name = (
                        f"{volume_label} ({letter}:)"
                        if volume_label
                        else f"{letter}:"
                    )
                    drives.append(
                        {
                            "name": display_name,
                            "path": str(drive),
                            "type": "drive",
                        }
                    )

            return drives

        root = Path("/")

        return [
            {
                "name": "/",
                "path": str(root),
                "type": "drive",
            }
        ]

    @staticmethod
    def _get_volume_label(drive: Path) -> str:
        """Return a Windows volume label when the drive exposes one."""
        if os.name != "nt":
            return ""

        try:
            import ctypes
            from ctypes import wintypes

            volume_name = ctypes.create_unicode_buffer(261)
            filesystem_name = ctypes.create_unicode_buffer(261)
            get_volume_information = ctypes.WinDLL(
                "kernel32",
                use_last_error=True,
            ).GetVolumeInformationW
            dword_pointer = ctypes.POINTER(wintypes.DWORD)
            get_volume_information.argtypes = [
                wintypes.LPCWSTR,
                wintypes.LPWSTR,
                wintypes.DWORD,
                dword_pointer,
                dword_pointer,
                dword_pointer,
                wintypes.LPWSTR,
                wintypes.DWORD,
            ]
            get_volume_information.restype = wintypes.BOOL

            succeeded = get_volume_information(
                str(drive),
                volume_name,
                len(volume_name),
                None,
                None,
                None,
                filesystem_name,
                len(filesystem_name),
            )
        except (AttributeError, OSError, TypeError, ValueError):
            return ""

        return volume_name.value.strip() if succeeded else ""

    def list_directory(
        self,
        path: str | Path,
        *,
        show_files: bool = True,
        file_extensions: frozenset[str] | None = None,
    ) -> list[dict[str, str]]:
        """
        List the immediate contents of a directory.

        Directories are listed first, followed by files.
        Hidden entries are not excluded automatically.
        """
        directory = self._resolve_directory(path)

        try:
            entries = list(directory.iterdir())
        except PermissionError as exc:
            raise PermissionDeniedError(
                f"Permission denied: {directory}"
            ) from exc
        except OSError as exc:
            raise FileBrowserError(
                f"Unable to read directory: {directory}"
            ) from exc

        results = []

        for entry in entries:
            try:
                if entry.is_dir():
                    results.append(
                        {
                            "name": entry.name,
                            "path": str(entry),
                            "type": "directory",
                        }
                    )
                elif (
                    show_files
                    and entry.is_file()
                    and (
                        file_extensions is None
                        or entry.suffix.casefold() in file_extensions
                    )
                ):
                    results.append(
                        {
                            "name": entry.name,
                            "path": str(entry),
                            "type": "file",
                        }
                    )
            except PermissionError:
                # An inaccessible entry should not prevent listing
                # the remaining entries.
                continue
            except OSError:
                continue

        results.sort(
            key=lambda item: (
                item["type"] != "directory",
                item["name"].casefold(),
            )
        )

        return results

    def get_entry(
        self,
        path: str | Path,
        *,
        expected_type: EntryType,
    ) -> dict[str, str]:
        """Validate a selected file or directory and return its metadata."""
        entry = self._resolve_path(path)

        try:
            if expected_type == "directory" and not entry.is_dir():
                raise InvalidPathError(
                    f"Expected a directory: {entry}"
                )

            if expected_type in {"file", "image"} and not entry.is_file():
                raise InvalidPathError(
                    f"Expected a file: {entry}"
                )

            if (
                expected_type == "image"
                and entry.suffix.casefold() not in self.IMAGE_EXTENSIONS
            ):
                raise InvalidPathError(
                    f"Expected an image file: {entry}"
                )
        except PermissionError as exc:
            raise PermissionDeniedError(
                f"Permission denied: {entry}"
            ) from exc
        except OSError as exc:
            raise FileBrowserError(
                f"Unable to access path: {entry}"
            ) from exc

        return {
            "name": entry.name or str(entry),
            "path": str(entry),
            "type": expected_type,
        }

    @staticmethod
    def _resolve_path(path: str | Path) -> Path:
        """Validate and normalize a filesystem path."""
        if not str(path).strip():
            raise InvalidPathError("Path cannot be empty.")

        try:
            resolved = Path(path).resolve(strict=True)
        except (OSError, RuntimeError, ValueError) as exc:
            raise InvalidPathError(
                f"Invalid or inaccessible path: {path}"
            ) from exc

        return resolved

    def _resolve_directory(self, path: str | Path) -> Path:
        """Validate that the supplied path is an accessible directory."""
        directory = self._resolve_path(path)

        try:
            if not directory.is_dir():
                raise InvalidPathError(
                    f"Path is not a directory: {directory}"
                )
        except PermissionError as exc:
            raise PermissionDeniedError(
                f"Permission denied: {directory}"
            ) from exc
        except OSError as exc:
            raise FileBrowserError(
                f"Unable to access directory: {directory}"
            ) from exc

        return directory
