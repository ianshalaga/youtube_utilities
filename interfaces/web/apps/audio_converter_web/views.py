import subprocess

from django.shortcuts import render
from django.views import View

from applications.audio_converter.input import AudioConverterInput
from composition.audio_converter import AudioConverterProcessorFactory

from .forms import AudioConverterForm


class IndexView(View):
    template_name = "audio_converter_web/index.html"

    def get(self, request, *args, **kwargs):
        return render(request, self.template_name, {"form": AudioConverterForm()})

    def post(self, request, *args, **kwargs):
        form = AudioConverterForm(request.POST)
        if not form.is_valid():
            return render(request, self.template_name, {"form": form})

        data = form.cleaned_data
        try:
            result = AudioConverterProcessorFactory.create_processor().process(
                AudioConverterInput(
                    source_path=data["source_path"],
                    output_dir=data["output_dir"],
                )
            )
        except (OSError, RuntimeError, ValueError, subprocess.SubprocessError) as error:
            form.add_error(None, str(error))
            return render(request, self.template_name, {"form": form})

        return render(
            request,
            self.template_name,
            {
                "form": AudioConverterForm(initial={
                    "source_path": result.source_path,
                    "output_dir": result.output_path.parent,
                }),
                "result": result,
            },
        )
