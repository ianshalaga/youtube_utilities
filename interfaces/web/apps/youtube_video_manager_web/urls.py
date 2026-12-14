from django.urls import path

from . import views

app_name = "youtube_video_manager"

urlpatterns = [
    path("", views.IndexView.as_view(), name="index"),
    path("jobs/<int:job_id>/", views.JobDetailView.as_view(), name="job_detail"),
    path("tasks/<str:task_id>/", views.TaskProgressView.as_view(), name="task_progress"),
    path(
        "tasks/<str:task_id>/status/",
        views.TaskStatusView.as_view(),
        name="task_status",
    ),
]
