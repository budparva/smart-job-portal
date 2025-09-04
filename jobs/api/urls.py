from django.urls import path
from .views import (
    JobListView, JobDetailView, ApplyToJobView, MyApplicationsListView, RecentJobsView,
)

app_name = 'jobs_api'

urlpatterns = [
    path('jobs/', JobListView.as_view(), name='job-list'),
    path('jobs/recent/', RecentJobsView.as_view(), name='job-recent'),
    path('jobs/<int:pk>/', JobDetailView.as_view(), name='job-detail'),
    path('jobs/<int:pk>/apply/', ApplyToJobView.as_view(), name='job-apply'),
    path('my/applications/', MyApplicationsListView.as_view(), name='my-applications'),
]
