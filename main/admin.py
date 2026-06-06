from django.contrib import admin
from .models import UserProfile, News


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'avatar']


@admin.register(News)
class NewsAdmin(admin.ModelAdmin):
    list_display = ['title', 'created_at', 'is_published']
    prepopulated_fields = {'slug': ('title',)}
    list_filter = ['is_published', 'created_at']
