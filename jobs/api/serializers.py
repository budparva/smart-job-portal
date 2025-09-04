from rest_framework import serializers
from jobs.models import Job, Application


class JobSerializer(serializers.ModelSerializer):
    employer_email = serializers.EmailField(source='employer.email', read_only=True)

    class Meta:
        model = Job
        fields = [
            'id', 'title', 'description', 'location', 'salary', 'is_active',
            'status', 'created_at', 'updated_at', 'employer_email'
        ]
        read_only_fields = ['status', 'created_at', 'updated_at', 'employer_email']


class ApplicationCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Application
        fields = ['id', 'resume', 'cover_letter']

    def create(self, validated_data):
        request = self.context['request']
        job = self.context['job']
        return Application.objects.create(
            job=job,
            applicant=request.user,
            **validated_data
        )


class MyApplicationSerializer(serializers.ModelSerializer):
    job = JobSerializer(read_only=True)

    class Meta:
        model = Application
        fields = ['id', 'job', 'status', 'applied_at']
