import os
from celery import Celery

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'smart_job_portal.settings')

app = Celery('smart_job_portal')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()
