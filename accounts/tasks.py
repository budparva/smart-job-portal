from celery import shared_task
from PIL import Image
from django.core.files.base import ContentFile
from io import BytesIO
from .models import UserProfile


@shared_task
def generate_profile_thumbnail(profile_id):
    profile = UserProfile.objects.filter(id=profile_id).first()
    if not profile or not profile.avatar:
        return
    try:
        img = Image.open(profile.avatar)
        img = img.convert('RGB')
        img.thumbnail((200, 200))
        buffer = BytesIO()
        img.save(buffer, format='JPEG', quality=85)
        buffer.seek(0)
        profile.avatar_thumbnail.save(
            f"thumb_{profile.avatar.name.split('/')[-1]}",
            ContentFile(buffer.read()),
            save=True,
        )
    except Exception:
        # Silently ignore thumbnail errors
        return
