from django.db import models
from django.conf import settings
from django.utils import timezone
from django.db.models.signals import post_save
from django.dispatch import receiver
from core.email_utils import send_job_status_update
from core.models import Notification


class ActiveJobManager(models.Manager):
    """
    Custom manager for active jobs only
    """
    def get_queryset(self):
        return super().get_queryset().filter(is_active=True, status='approved')


class Job(models.Model):
    """
    Job model for job listings
    """
    STATUS_CHOICES = (
        ('pending', 'Pending Approval'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    )
    
    employer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='jobs')
    title = models.CharField(max_length=200)
    description = models.TextField()
    location = models.CharField(max_length=100)
    salary = models.CharField(max_length=100)
    is_active = models.BooleanField(default=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    admin_notes = models.TextField(blank=True, help_text="Admin notes for rejection or modification requests")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Managers
    objects = models.Manager()  # Default manager
    active = ActiveJobManager()  # Custom manager for active jobs
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return self.title


@receiver(post_save, sender=Job)
def notify_employer_on_status_change(sender, instance, created, **kwargs):
    """
    Send email notification when a job's status changes
    """
    # Only send notification if job was not just created (status update)
    # Or if it was created with a non-pending status (direct approval/rejection)
    if not created or (created and instance.status != 'pending'):
        send_job_status_update(instance)
        try:
            Notification.objects.create(
                user=instance.employer,
                title=f'Job status updated: {instance.title}',
                body=f'Status: {instance.get_status_display()}',
            )
        except Exception:
            pass


class Application(models.Model):
    """
    Application model for job applications
    """
    STATUS_CHOICES = (
        ('pending', 'Pending'),
        ('under_review', 'Under Review'),
        ('accepted', 'Accepted'),
        ('rejected', 'Rejected'),
    )
    
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='applications')
    applicant = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='applications')
    resume = models.FileField(upload_to='resumes/')
    cover_letter = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    applied_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ('job', 'applicant')
        ordering = ['-applied_at']
    
    def __str__(self):
        return f"{self.applicant.email} applied for {self.job.title}"
