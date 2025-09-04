from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404
from django.core.cache import cache
from jobs.models import Job, Application
from .serializers import JobSerializer, ApplicationCreateSerializer, MyApplicationSerializer
from .permissions import IsEmployer, IsJobOwner
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from core.models import Notification


class JobListView(generics.ListAPIView):
    queryset = Job.active.all()
    serializer_class = JobSerializer
    permission_classes = [permissions.AllowAny]

    @method_decorator(cache_page(60))
    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)


class JobDetailView(generics.RetrieveAPIView):
    queryset = Job.active.all()
    serializer_class = JobSerializer
    permission_classes = [permissions.AllowAny]


class ApplyToJobView(generics.CreateAPIView):
    serializer_class = ApplicationCreateSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_serializer_context(self):
        context = super().get_serializer_context()
        job = get_object_or_404(Job, pk=self.kwargs['pk'], is_active=True, status='approved')
        context.update({'job': job})
        return context

    def perform_create(self, serializer):
        job = self.get_serializer_context()['job']
        applicant = self.request.user
        exists = Application.objects.filter(job=job, applicant=applicant).exists()
        if exists:
            from rest_framework.exceptions import ValidationError
            raise ValidationError({'detail': 'You have already applied to this job.'})
        application = serializer.save()
        try:
            Notification.objects.create(
                user=job.employer,
                title=f'New application for: {job.title}',
                body=f'Applicant: {applicant.email}',
            )
        except Exception:
            pass


class RecentJobsView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, *args, **kwargs):
        try:
            limit = int(request.query_params.get('limit', 5))
        except ValueError:
            limit = 5
        limit = max(1, min(limit, 20))

        cache_key = f"recent_jobs_{limit}"
        payload = cache.get(cache_key)
        if payload is None:
            jobs = Job.active.all()[:limit]
            data = JobSerializer(jobs, many=True).data
            payload = {'count': len(data), 'results': data}
            try:
                cache.set(cache_key, payload, timeout=60)
            except Exception:
                pass
        return Response(payload)


class EmployerJobCreateView(generics.CreateAPIView):
    serializer_class = JobSerializer
    permission_classes = [permissions.IsAuthenticated, IsEmployer]

    def perform_create(self, serializer):
        serializer.save(employer=self.request.user, status='pending')


class EmployerJobUpdateView(generics.RetrieveUpdateAPIView):
    queryset = Job.objects.all()
    serializer_class = JobSerializer
    permission_classes = [permissions.IsAuthenticated, IsEmployer, IsJobOwner]


class EmployerJobDeleteView(generics.DestroyAPIView):
    queryset = Job.objects.all()
    serializer_class = JobSerializer
    permission_classes = [permissions.IsAuthenticated, IsEmployer, IsJobOwner]


class MyApplicationsListView(generics.ListAPIView):
    serializer_class = MyApplicationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Application.objects.filter(applicant=self.request.user).select_related('job')
