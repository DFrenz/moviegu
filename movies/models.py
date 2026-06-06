from django.db import models
from django.contrib.auth.models import User
from django.urls import reverse


class Person(models.Model):
    name = models.CharField(max_length=200, verbose_name='Имя')
    original_name = models.CharField(max_length=200, blank=True, null=True, verbose_name='Оригинальное имя')
    photo = models.ImageField(upload_to='persons/', blank=True, null=True, verbose_name='Фото')
    birth_date = models.DateField(blank=True, null=True, verbose_name='Дата рождения')
    death_date = models.DateField(blank=True, null=True, verbose_name='Дата смерти')
    bio = models.TextField(blank=True, verbose_name='Биография')
    birthplace = models.CharField(max_length=200, blank=True, verbose_name='Место рождения')

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата добавления'
    )

    class Meta:
        verbose_name = 'Персона'
        verbose_name_plural = 'Персоны'
        ordering = ['name']

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('movies:person_detail', args=[str(self.id)])


class Genre(models.Model):
    """Жанры фильмов"""
    name = models.CharField(max_length=100, unique=True, verbose_name='Жанр')
    slug = models.SlugField(max_length=100, unique=True, verbose_name='URL-имя')

    class Meta:
        verbose_name = 'Жанр'
        verbose_name_plural = 'Жанры'
        ordering = ['name']

    def __str__(self):
        return self.name


class Title(models.Model):
    TYPE_CHOICES = [
        ('movie', 'Фильм'),
        ('series', 'Сериал'),
        ('anime', 'Аниме'),
        ('cartoon', 'Мультфильм'),
    ]

    title = models.CharField(max_length=500, verbose_name='Название')
    original_title = models.CharField(max_length=500, blank=True, null=True, verbose_name='Оригинальное название')
    year = models.IntegerField(blank=True, null=True, verbose_name='Год выпуска')
    type = models.CharField(max_length=20, choices=TYPE_CHOICES, verbose_name='Тип')
    genres = models.ManyToManyField(Genre, blank=True, related_name='titles', verbose_name='Жанры')
    description = models.TextField(blank=True, verbose_name='Описание')
    poster = models.ImageField(upload_to='posters/', blank=True, null=True, verbose_name='Постер')
    duration = models.IntegerField(blank=True, null=True, verbose_name='Длительность (мин)')
    country = models.CharField(max_length=100, blank=True, verbose_name='Страна')

    persons = models.ManyToManyField(Person, through='TitlePerson', related_name='titles', verbose_name='Участники')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата добавления')

    search_index = models.TextField(blank=True, editable=False, verbose_name='Поисковый индекс')

    class Meta:
        verbose_name = 'Фильм/Сериал'
        verbose_name_plural = 'Фильмы/Сериалы'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['title']),
            models.Index(fields=['year']),
            models.Index(fields=['search_index']),
        ]

    def save(self, *args, **kwargs):
        search_text = f"{self.title or ''} {self.original_title or ''}".lower()
        self.search_index = search_text
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.title} ({self.year})"

    def get_absolute_url(self):
        return reverse('movies:movies_detail', args=[str(self.id)])


class Role(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name='Название роли')
    slug = models.SlugField(max_length=100, unique=True, verbose_name='URL-имя')

    class Meta:
        verbose_name = 'Роль'
        verbose_name_plural = 'Роли'

    def __str__(self):
        return self.name


class TitlePerson(models.Model):
    title = models.ForeignKey(Title, on_delete=models.CASCADE, verbose_name='Фильм')
    person = models.ForeignKey(Person, on_delete=models.CASCADE, verbose_name='Персона')
    role = models.ForeignKey(Role, on_delete=models.CASCADE, verbose_name='Роль')
    character_name = models.CharField(max_length=200, blank=True, null=True, verbose_name='Имя персонажа')

    class Meta:
        verbose_name = 'Участник фильма'
        verbose_name_plural = 'Участники фильмов'
        unique_together = ['title', 'person', 'role', 'character_name']
        ordering = ['role', 'character_name']

    def __str__(self):
        return f"{self.person.name} - {self.role.name} в '{self.title.title}'"


class Review(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='Пользователь')
    title = models.ForeignKey(Title, on_delete=models.CASCADE, related_name='reviews', verbose_name='Фильм')
    rating = models.IntegerField(choices=[(i, str(i)) for i in range(1, 11)], verbose_name='Оценка')
    text = models.TextField(verbose_name='Текст отзыва')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='Дата создания')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Дата обновления')

    class Meta:
        verbose_name = 'Отзыв'
        verbose_name_plural = 'Отзывы'
        unique_together = ['user', 'title']
        ordering = ['-created_at']

    def __str__(self):
        return f"Отзыв {self.user.username} на '{self.title.title}'"


class UserTitleList(models.Model):
    STATUS_CHOICES = [
        ('planned', 'Запланировано'),
        ('watching', 'Смотрю'),
        ('watched', 'Просмотрено'),
        ('onhold', 'Отложено'),
        ('dropped', 'Брошено'),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='title_list',
        verbose_name='Пользователь'
    )
    title = models.ForeignKey(
        Title,
        on_delete=models.CASCADE,
        related_name='in_lists',
        verbose_name='Фильм'
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        verbose_name='Статус'
    )
    added_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата добавления'
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='Дата обновления'
    )

    class Meta:
        verbose_name = 'Список пользователя'
        verbose_name_plural = 'Списки пользователей'
        unique_together = ['user', 'title']
        ordering = ['-updated_at']
        indexes = [
            models.Index(fields=['user', 'status']),
        ]

    def __str__(self):
        return f"{self.user.username} - {self.get_status_display()}: {self.title.title}"
