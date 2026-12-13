from pathlib import Path
import mimetypes

from django.http import FileResponse, JsonResponse
from django.views import View
from django.shortcuts import render

from .services import (
    FileBrowserError,
    FileBrowserService,
    InvalidPathError,
    PermissionDeniedError,
)

from core.config_manager import ConfigManager


class FileBrowserView(View):
    """Expose filesystem browsing operations through HTTP."""

    
    @staticmethod
    def _resolve_default_directory(
        path: str | Path,
        *,
        is_file_path: bool = False,
    ) -> Path:
        """Find the closest existing directory, ascending from a path."""
        candidate = Path(path).expanduser()

        if is_file_path:
            candidate = candidate.parent

        while True:
            try:
                if candidate.is_dir():
                    return candidate.resolve(strict=True)
            except (OSError, RuntimeError, ValueError):
                pass

            parent = candidate.parent

            if parent == candidate:
                raise InvalidPathError(
                    f"No existing directory could be found for: {path}"
                )

            candidate = parent


    def get(self, request):
        action = request.GET.get("action")

        if action is None:
            return render(
                request,
                "file_browser/browse.html",
            )
            
        browser = FileBrowserService()

        if action == "preview":
            path = request.GET.get("path")

            if not path:
                return JsonResponse({"error": "An image path is required."}, status=400)

            try:
                entry = browser.get_entry(path, expected_type="image")
                content_type = mimetypes.guess_type(entry["path"])[0]
                return FileResponse(
                    open(entry["path"], "rb"),
                    content_type=content_type or "application/octet-stream",
                )
            except PermissionDeniedError as exc:
                return JsonResponse({"error": str(exc)}, status=403)
            except (InvalidPathError, FileBrowserError) as exc:
                return JsonResponse({"error": str(exc)}, status=400)
            except OSError as exc:
                return JsonResponse({"error": f"Unable to read image: {exc}"}, status=400)

        if action == "default":
            target = request.GET.get("target", "").lower()
            config = ConfigManager()

            if target == "audios":
                configured_path = config.video_music_default_audios_dir
            elif target == "video":
                configured_path = config.video_music_default_video_path
            elif target == "directory":
                configured_path = config.video_joiner_default_videos_dir
            else:
                return JsonResponse({
                    "error": "Target must be 'audios', 'video' or 'directory'.",
                }, status=400)

            try:
                directory = self._resolve_default_directory(
                    configured_path,
                    is_file_path=(target == "video"),
                )

                return JsonResponse({
                    "path": str(directory),
                    "entries": browser.list_directory(directory),
                })

            except InvalidPathError as exc:
                return JsonResponse({"error": str(exc)}, status=400)
            except PermissionDeniedError as exc:
                return JsonResponse({"error": str(exc)}, status=403)
            except FileBrowserError as exc:
                return JsonResponse({"error": str(exc)}, status=400)

        try:
            if action == "drives":
                return JsonResponse({
                    "entries": browser.list_drives(),
                })

            if action == "list":
                path = request.GET.get("path")

                if not path:
                    return JsonResponse({
                        "error": "A directory path is required.",
                    }, status=400)

                show_files = (
                    request.GET.get("show_files", "true").lower()
                    in {"true", "1", "yes"}
                )
                file_filter = request.GET.get("filter", "").lower()

                if file_filter not in {"", "images"}:
                    return JsonResponse({"error": "Unsupported file filter."}, status=400)

                return JsonResponse({
                    "path": str(Path(path)),
                    "entries": browser.list_directory(
                        path,
                        show_files=show_files,
                        file_extensions=(
                            browser.IMAGE_EXTENSIONS
                            if file_filter == "images"
                            else None
                        ),
                    ),
                })

            return JsonResponse({
                "error": f"Unknown action: {action}",
            }, status=400)

        except InvalidPathError as exc:
            return JsonResponse({"error": str(exc)}, status=400)
        except PermissionDeniedError as exc:
            return JsonResponse({"error": str(exc)}, status=403)
        except FileBrowserError as exc:
            return JsonResponse({"error": str(exc)}, status=400)


class FileBrowserSelectionView(View):
    """Validate a file or directory selection."""

    def post(self, request):
        path = request.POST.get("path", "")
        entry_type = request.POST.get("type", "")

        if entry_type not in {"file", "directory", "image"}:
            return JsonResponse({
                "error": "Type must be 'file', 'image' or 'directory'.",
            }, status=400)

        browser = FileBrowserService()

        try:
            entry = browser.get_entry(
                path,
                expected_type=entry_type,
            )

            return JsonResponse({"selection": entry})

        except InvalidPathError as exc:
            return JsonResponse({"error": str(exc)}, status=400)
        except PermissionDeniedError as exc:
            return JsonResponse({"error": str(exc)}, status=403)
        except FileBrowserError as exc:
            return JsonResponse({"error": str(exc)}, status=400)
