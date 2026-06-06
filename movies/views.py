from django.shortcuts import get_object_or_404, redirect
from django.views.generic import DetailView, ListView, View
from django.db.models import Avg
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from .models import Title, Person, UserTitleList, Review, Genre


class MovieListView(ListView):
    model = Title
    template_name = 'movies/movie_list.html'
    context_object_name = 'movies'
    paginate_by = 24

    def get_queryset(self):
        queryset = super().get_queryset()

        search_query = self.request.GET.get('search', '').strip()
        if search_query:
            queryset = queryset.filter(search_index__icontains=search_query.lower())

        genre_filters = self.request.GET.getlist('genre', [])
        if genre_filters:
            for genre_id in genre_filters:
                queryset = queryset.filter(genres__id=genre_id)

        type_filter = self.request.GET.get('type', '')
        if type_filter and type_filter in dict(Title.TYPE_CHOICES):
            queryset = queryset.filter(type=type_filter)

        year_from = self.request.GET.get('year_from', '')
        year_to = self.request.GET.get('year_to', '')
        if year_from:
            queryset = queryset.filter(year__gte=int(year_from))
        if year_to:
            queryset = queryset.filter(year__lte=int(year_to))

        rating_from = self.request.GET.get('rating_from', '')
        rating_to = self.request.GET.get('rating_to', '')
        sort_by = self.request.GET.get('sort', 'date')

        need_avg = rating_from or rating_to or sort_by == 'rating'

        if need_avg:
            queryset = queryset.annotate(avg_rating=Avg('reviews__rating'))
            if rating_from:
                queryset = queryset.filter(avg_rating__gte=float(rating_from))
            if rating_to:
                queryset = queryset.filter(avg_rating__lte=float(rating_to))

        if sort_by == 'name':
            queryset = queryset.order_by('title')
        elif sort_by == 'year':
            queryset = queryset.order_by('-year')
        elif sort_by == 'rating':
            queryset = queryset.order_by('-avg_rating')

        return queryset.distinct()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['search_query'] = self.request.GET.get('search', '')
        context['type_filter'] = self.request.GET.get('type', '')
        context['sort_by'] = self.request.GET.get('sort', 'date')
        context['type_choices'] = Title.TYPE_CHOICES
        context['year_from'] = self.request.GET.get('year_from', '')
        context['year_to'] = self.request.GET.get('year_to', '')
        context['rating_from'] = self.request.GET.get('rating_from', '')
        context['rating_to'] = self.request.GET.get('rating_to', '')
        context['genre_filter'] = self.request.GET.get('genre', '')
        context['all_genres'] = Genre.objects.all()
        context['selected_genres'] = self.request.GET.getlist('genre', [])
        return context


class MovieDetailView(DetailView):
    model = Title
    template_name = 'movies/movies_detail.html'
    context_object_name = 'movie'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        avg_rating = self.object.reviews.aggregate(Avg('rating'))['rating__avg']
        context['avg_rating'] = round(avg_rating, 1) if avg_rating else None
        context['reviews_count'] = self.object.reviews.count()

        title_persons = self.object.titleperson_set.select_related('person', 'role').all()
        crew = {}
        for tp in title_persons:
            role_name = tp.role.name
            if role_name not in crew:
                crew[role_name] = []
            crew[role_name].append({
                'person': tp.person,
                'character_name': tp.character_name
            })
        context['crew'] = crew

        context['reviews'] = self.object.reviews.select_related('user', 'user__profile').all()

        if self.request.user.is_authenticated:
            context['user_review'] = self.object.reviews.filter(user=self.request.user).first()

        context['status_choices'] = UserTitleList.STATUS_CHOICES

        if self.request.user.is_authenticated:
            user_status = UserTitleList.objects.filter(
                user=self.request.user,
                title=self.object
            ).first()
            context['user_status'] = user_status

        return context


class PersonDetailView(DetailView):
    model = Person
    template_name = 'movies/person_detail.html'
    context_object_name = 'person'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        filmography = self.object.titleperson_set.select_related('title', 'role').all().order_by('-title__year')
        grouped_filmography = {}
        for credit in filmography:
            role_name = credit.role.name
            if role_name not in grouped_filmography:
                grouped_filmography[role_name] = []
            grouped_filmography[role_name].append(credit)
        context['filmography'] = grouped_filmography
        return context


class SetTitleStatusView(LoginRequiredMixin, View):

    def post(self, request, pk, status):
        title = get_object_or_404(Title, pk=pk)

        if status == 'remove':
            UserTitleList.objects.filter(user=request.user, title=title).delete()
            messages.success(request, f'"{title.title}" удалён из списка')
        elif status in dict(UserTitleList.STATUS_CHOICES):
            obj, created = UserTitleList.objects.update_or_create(
                user=request.user,
                title=title,
                defaults={'status': status}
            )
            if created:
                messages.success(request, f'"{title.title}" добавлен в список')
            else:
                messages.success(request, f'Статус "{title.title}" обновлён')

        return redirect('movies:movies_detail', pk=title.id)


class AddReviewView(LoginRequiredMixin, View):

    def post(self, request, pk):
        title = get_object_or_404(Title, pk=pk)
        rating = request.POST.get('rating')
        text = request.POST.get('text', '')

        if rating and 1 <= int(rating) <= 10:
            obj, created = Review.objects.update_or_create(
                user=request.user,
                title=title,
                defaults={
                    'rating': int(rating),
                    'text': text
                }
            )
            if created:
                messages.success(request, 'Оценка сохранена!')
            else:
                messages.success(request, 'Оценка обновлена!')
        else:
            messages.error(request, 'Выберите оценку от 1 до 10')

        return redirect('movies:movies_detail', pk=title.id)


class DeleteReviewView(LoginRequiredMixin, View):

    def post(self, request, pk):
        review = get_object_or_404(Review, pk=pk)
        title_id = review.title.id

        if request.user == review.user or request.user.is_staff:
            review.delete()
            messages.success(request, 'Отзыв удалён')
        else:
            messages.error(request, 'Нет прав для удаления')

        return redirect('movies:movies_detail', pk=title_id)


from django.urls import reverse
from django.contrib.auth.mixins import UserPassesTestMixin
from django.views.generic import CreateView


class AddTitleView(UserPassesTestMixin, CreateView):
    model = Title
    template_name = 'movies/add_title.html'
    fields = ['title', 'original_title', 'type', 'year', 'duration', 'country', 'description', 'poster', 'genres']

    def test_func(self):
        return self.request.user.is_staff

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['all_genres'] = Genre.objects.all()
        return context

    def get_success_url(self):
        messages.success(self.request, f'"{self.object.title}" добавлен!')
        return reverse('movies:movies_detail', kwargs={'pk': self.object.pk})
