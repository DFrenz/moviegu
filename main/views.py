from django.contrib import messages
from django.contrib.auth.mixins import UserPassesTestMixin
from django.urls import reverse
from django.views.generic import TemplateView, DetailView, ListView, CreateView
from django.shortcuts import get_object_or_404
from django.apps import apps
from django.contrib.auth.models import User
from django.db.models import Avg
from .models import News
from django.utils.text import slugify


class HomeView(TemplateView):
    template_name = 'main/index.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        Title = apps.get_model('movies', 'Title')
        News = apps.get_model('main', 'News')

        context['latest_titles'] = Title.objects.all().order_by('-created_at')[:6]

        context['popular_movies'] = Title.objects.filter(type='movie').annotate(
            avg_rating=Avg('reviews__rating')
        ).order_by('-avg_rating')[:6]

        context['popular_series'] = Title.objects.filter(type='series').annotate(
            avg_rating=Avg('reviews__rating')
        ).order_by('-avg_rating')[:6]

        context['popular_cartoons'] = Title.objects.filter(type='cartoon').annotate(
            avg_rating=Avg('reviews__rating')
        ).order_by('-avg_rating')[:6]

        context['popular_anime'] = Title.objects.filter(type='anime').annotate(
            avg_rating=Avg('reviews__rating')
        ).order_by('-avg_rating')[:6]

        context['latest_news'] = News.objects.filter(is_published=True)[:4]
        return context


class UserProfileView(DetailView):
    model = User
    template_name = 'main/user_profile.html'
    context_object_name = 'profile_user'
    slug_field = 'username'
    slug_url_kwarg = 'username'

    def get_object(self):
        if 'username' in self.kwargs:
            return get_object_or_404(User, username=self.kwargs['username'])
        elif self.request.user.is_authenticated:
            return self.request.user
        return None

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        if self.object:
            UserTitleList = apps.get_model('movies', 'UserTitleList')
            Review = apps.get_model('movies', 'Review')

            user_lists = UserTitleList.objects.filter(
                user=self.object
            ).select_related('title')

            title_ids = user_lists.values_list('title_id', flat=True)

            ratings = Review.objects.filter(
                title_id__in=title_ids
            ).values('title_id').annotate(
                avg_rating=Avg('rating')
            )
            ratings_dict = {
                r['title_id']: round(r['avg_rating'], 1)
                for r in ratings
            }

            my_ratings = Review.objects.filter(
                user=self.object,
                title_id__in=title_ids
            ).values('title_id', 'rating')
            my_ratings_dict = {r['title_id']: r['rating'] for r in my_ratings}

            stats = {
                'total': user_lists.count(),
                'reviews_count': Review.objects.filter(user=self.object).count(),
            }

            active_status = self.request.GET.get('status', 'planned')
            sort_by = self.request.GET.get('sort', 'date')

            lists = {}
            for status, status_display in UserTitleList.STATUS_CHOICES:
                status_titles = user_lists.filter(status=status)
                titles_with_rating = []
                for item in status_titles:
                    titles_with_rating.append({
                        'item': item,
                        'rating': ratings_dict.get(item.title_id, None),
                        'my_rating': my_ratings_dict.get(item.title_id, None),
                    })

                if sort_by == 'name':
                    titles_with_rating.sort(key=lambda x: x['item'].title.title.lower())
                elif sort_by == 'original_name':
                    titles_with_rating.sort(key=lambda x: (x['item'].title.original_title or '').lower())
                elif sort_by == 'year':
                    titles_with_rating.sort(key=lambda x: x['item'].title.year or 0, reverse=True)
                elif sort_by == 'rating':
                    titles_with_rating.sort(key=lambda x: x['rating'] or 0, reverse=True)
                elif sort_by == 'my_rating':
                    titles_with_rating.sort(key=lambda x: x['my_rating'] or 0, reverse=True)
                elif sort_by == 'type':
                    titles_with_rating.sort(key=lambda x: x['item'].title.type)

                lists[status] = {
                    'display': status_display,
                    'count': status_titles.count(),
                    'titles': titles_with_rating,
                    'is_active': status == active_status
                }

            context['stats'] = stats
            context['lists'] = lists
            context['active_status'] = active_status
            context['sort_by'] = sort_by
            context['is_own_profile'] = (self.request.user == self.object)

        return context


class NewsListView(ListView):
    model = News
    template_name = 'main/news_list.html'
    context_object_name = 'news'
    paginate_by = 12

    def get_queryset(self):
        return News.objects.filter(is_published=True)


class NewsDetailView(DetailView):
    model = News
    template_name = 'main/news_detail.html'
    context_object_name = 'news'
    slug_field = 'slug'


class AddNewsView(UserPassesTestMixin, CreateView):
    model = News
    template_name = 'main/add_news.html'
    fields = ['title', 'content', 'image']

    def test_func(self):
        return self.request.user.is_staff

    def form_valid(self, form):
        form.instance.slug = slugify(form.instance.title)
        if not form.instance.slug:
            form.instance.slug = f'news-{News.objects.count() + 1}'
        elif News.objects.filter(slug=form.instance.slug).exists():
            form.instance.slug = f"{form.instance.slug}-{News.objects.count() + 1}"
        return super().form_valid(form)

    def get_success_url(self):
        messages.success(self.request, f'Новость "{self.object.title}" опубликована!')
        return reverse('main:news_detail', kwargs={'slug': self.object.slug})