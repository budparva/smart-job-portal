from celery import shared_task
from django.core.mail import send_mail


@shared_task
def send_email_async(subject: str, message: str, recipient_list: list[str], from_email: str = 'noreply@smartjobportal.com') -> None:
    send_mail(
        subject,
        message,
        from_email,
        recipient_list,
        fail_silently=True,
    )


