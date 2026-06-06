from django.contrib import admin
from .models import Title, Person, Role, TitlePerson, Review, UserTitleList, Genre


class TitlePersonInline(admin.TabularInline):
    model = TitlePerson
    extra = 1
    verbose_name = 'Участник'
    verbose_name_plural = 'Участники фильма'


@admin.register(Genre)
class GenreAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug']
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Title)
class TitleAdmin(admin.ModelAdmin):
    list_display = ['title', 'original_title', 'year', 'type', 'created_at']
    list_filter = ['type', 'year', 'country']
    search_fields = ['search_index']
    inlines = [TitlePersonInline]

    fieldsets = (
        ('Основная информация', {
            'fields': ('title', 'original_title', 'type', 'genres', 'description')
        }),
        ('Детали', {
            'fields': ('year', 'duration', 'country', 'poster')
        }),
    )


@admin.register(Person)
class PersonAdmin(admin.ModelAdmin):
    list_display = ['name', 'original_name', 'birth_date', 'birthplace']
    search_fields = ['name', 'original_name']

    fieldsets = (
        ('Основная информация', {
            'fields': ('name', 'original_name', 'photo', 'bio')
        }),
        ('Даты и место', {
            'fields': ('birth_date', 'death_date', 'birthplace')
        }),
    )


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug']
    prepopulated_fields = {'slug': ('name',)}


@admin.register(TitlePerson)
class TitlePersonAdmin(admin.ModelAdmin):
    list_display = ['title', 'person', 'role', 'character_name']
    list_filter = ['role']
    search_fields = ['title__title', 'person__name', 'character_name']


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ['user', 'title', 'rating', 'created_at']
    list_filter = ['rating', 'created_at']
    search_fields = ['user__username', 'title__title', 'text']


@admin.register(UserTitleList)
class UserTitleListAdmin(admin.ModelAdmin):
    list_display = ['user', 'title', 'status', 'added_at']
    list_filter = ['status', 'added_at']
    search_fields = ['user__username', 'title__title']
