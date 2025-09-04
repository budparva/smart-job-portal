from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, UserProfile


class CustomUserAdmin(UserAdmin):
    """
    Custom admin class for User model
    """
    list_display = ('username', 'email', 'is_employer', 'is_seeker', 'email_verified', 'is_staff')
    list_filter = ('is_employer', 'is_seeker', 'email_verified', 'is_staff')
    fieldsets = UserAdmin.fieldsets + (
        ('Role', {'fields': ('is_employer', 'is_seeker', 'email_verified')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Role', {'fields': ('is_employer', 'is_seeker')}),
    )
    search_fields = ('username', 'email')


admin.site.register(User, CustomUserAdmin)
@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user',)
