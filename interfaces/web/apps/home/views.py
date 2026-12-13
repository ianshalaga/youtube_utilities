from django.shortcuts import render
from django.views import View

from .catalog import APPLICATIONS


class IndexView(View):
    def get(self, request, *args, **kwargs):
        max_application_name_length = max(
            (len(application["name"]) for application in APPLICATIONS),
            default=0,
        )
        context = {
            "applications": APPLICATIONS,
            "application_card_min_width_em": round(
                max_application_name_length * 0.7 + 2.5,
                2,
            ),
        }

        return render(
            request,
            "home/index.html",
            context,
        )
