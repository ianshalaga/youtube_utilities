from django.urls import path

from .views import IndexView


app_name = "manifest_builder"

urlpatterns = [
    path("", IndexView.as_view(), name="index"),
]
