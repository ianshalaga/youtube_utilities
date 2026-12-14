from dataclasses import asdict
from pathlib import Path
from threading import Thread

from django.http import Http404, JsonResponse
from django.shortcuts import redirect, render
from django.views import View

from core.config_manager import ConfigManager
from applications.video_joiner.input import VideoJoinerInput
from .forms import VideoJoinerForm
from .progress.job_progress import ActiveVideoJoinerJobError
from .progress.job_runner import run_video_joiner_job
from .progress.runtime import job_registry


class IndexView(View):
    template_name = "video_joiner_web/index.html"

    @staticmethod
    def _initial(config: ConfigManager) -> dict:
        return {
            "max_items_per_dir": config.video_joiner_max_items_per_dir,
            "videos_dir": config.video_joiner_default_videos_dir,
            "output_dir": config.video_joiner_default_output_dir,
            "video_name": config.video_joiner_default_video_name,
            "target_duration": config.video_joiner_default_target_duration,
            "end_screens_dir": config.video_joiner_default_end_screens_dir or "",
            "random_end_screen": config.video_joiner_default_random_end_screen,
            "timestamps_prefix": config.video_joiner_default_timestamps_prefix,
            "timestamps_secuence": config.video_joiner_default_timestamps_secuence,
            "extra_description": config.video_joiner_default_extra_description,
        }

    def get(self, request, *args, **kwargs):
        return render(request, self.template_name, {"form": VideoJoinerForm(initial=self._initial(ConfigManager()))})

    def post(self, request, *args, **kwargs):
        form = VideoJoinerForm(request.POST)
        if not form.is_valid():
            return render(request, self.template_name, {"form": form})

        config = ConfigManager()
        data = form.cleaned_data
        videos_dir = Path(data["videos_dir"])
        output_dir_value = Path(data["output_dir"])
        output_dir = output_dir_value if output_dir_value.is_absolute() else videos_dir / output_dir_value
        end_screens_dir = Path(data["end_screens_dir"]) if data["end_screens_dir"] else None
        input_data = VideoJoinerInput(
            videos_dir=videos_dir,
            output_dir=output_dir,
            base_name=data["video_name"],
            max_items_per_dir=data["max_items_per_dir"],
            target_duration=data["target_duration"],
            end_screens_dir=end_screens_dir,
            random_end_screen=data["random_end_screen"],
            timestamps_prefix=data["timestamps_prefix"],
            timestamps_secuence=data["timestamps_secuence"],
            extra_description=data["extra_description"],
        )

        try:
            job_id = job_registry.create_job(videos_dir=videos_dir, output_dir=output_dir)
        except ActiveVideoJoinerJobError as error:
            form.add_error(None, f"Ya hay un trabajo activo. Espera a que termine ({error.job_id}).")
            return render(request, self.template_name, {"form": form})

        try:
            config.update_video_joiner_defaults(
                max_items_per_dir=data["max_items_per_dir"],
                default_videos_dir=videos_dir,
                default_output_dir=data["output_dir"],
                default_video_name=data["video_name"],
                default_target_duration=data["target_duration"],
                default_end_screens_dir=end_screens_dir,
                default_random_end_screen=data["random_end_screen"],
                default_timestamps_prefix=data["timestamps_prefix"],
                default_timestamps_secuence=data["timestamps_secuence"],
                default_extra_description=data["extra_description"],
            )
            Thread(target=run_video_joiner_job, args=(job_id, input_data), daemon=True).start()
        except Exception as error:
            job_registry.job_failed(job_id, error)

        return redirect("video_joiner:job_progress", job_id=job_id)


class JobProgressView(View):
    template_name = "video_joiner_web/job_progress.html"

    def get(self, request, job_id, *args, **kwargs):
        job = job_registry.get_job(job_id)
        if job is None:
            raise Http404("No existe un trabajo con ese identificador.")
        return render(request, self.template_name, {"job": job, "hide_home_navigation": True})


class JobResultView(View):
    template_name = "video_joiner_web/job_result.html"

    def get(self, request, job_id, *args, **kwargs):
        job = job_registry.get_job(job_id)
        if job is None:
            raise Http404("No existe un trabajo con ese identificador.")
        if job.status in {"queued", "running"}:
            return redirect("video_joiner:job_progress", job_id=job_id)
        return render(request, self.template_name, {"job": job})


class JobStatusView(View):
    def get(self, request, job_id, *args, **kwargs):
        job = job_registry.get_job(job_id)
        if job is None:
            raise Http404("No existe un trabajo con ese identificador.")
        return JsonResponse({"job": asdict(job)})
