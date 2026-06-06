from django.urls import path
from . import views

app_name = 'main'

urlpatterns = [
    path('', views.HomeView.as_view(), name='home'),
    path('profile/', views.UserProfileView.as_view(), name='my_profile'),
    path('profile/<str:username>/', views.UserProfileView.as_view(), name='user_profile'),
    path('news/', views.NewsListView.as_view(), name='news_list'),
    path('news/add/', views.AddNewsView.as_view(), name='add_news'),
    path('news/<slug:slug>/', views.NewsDetailView.as_view(), name='news_detail'),
]

