from django.db import models
from django.contrib.auth.models import AbstractUser
from django.utils.translation import gettext_lazy as _
from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver
import os


class User(AbstractUser):
    """
    Custom User model with roles for different user types.
    """
    email = models.EmailField(_('email address'), unique=True)
    is_employer = models.BooleanField(default=False)
    is_seeker = models.BooleanField(default=False)
    email_verified = models.BooleanField(default=False)
    
    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['username']
    
    def __str__(self):
        return self.email


def user_profile_upload_path(instance, filename):
    return os.path.join('profiles', str(instance.user_id), filename)


class UserProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='profile')
    avatar = models.ImageField(upload_to=user_profile_upload_path, blank=True, null=True)
    avatar_thumbnail = models.ImageField(upload_to=user_profile_upload_path, blank=True, null=True)
    resume = models.FileField(upload_to=user_profile_upload_path, blank=True, null=True)
    bio = models.TextField(blank=True)

    def __str__(self):
        return f"Profile of {self.user.email}"


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)


@receiver(post_save, sender=UserProfile)
def generate_avatar_thumbnail(sender, instance, **kwargs):
    if instance.avatar:
        # Attempt Celery; fallback to local generation when Celery disabled
        try:
            from django.conf import settings
            if getattr(settings, 'USE_CELERY', False):
                from .tasks import generate_profile_thumbnail
                generate_profile_thumbnail.delay(instance.id)
                return
        except Exception:
            pass
        # Local thumbnail generation fallback
        from PIL import Image
        from django.core.files.base import ContentFile
        from io import BytesIO
        try:
            img = Image.open(instance.avatar)
            img = img.convert('RGB')
            img.thumbnail((200, 200))
            buffer = BytesIO()
            img.save(buffer, format='JPEG', quality=85)
            buffer.seek(0)
            instance.avatar_thumbnail.save(
                f"thumb_{instance.avatar.name.split('/')[-1]}",
                ContentFile(buffer.read()),
                save=True,
            )
        except Exception:
            pass
