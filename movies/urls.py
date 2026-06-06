from django.urls import path
from . import views

app_name = 'movies'

urlpatterns = [
    path('', views.MovieListView.as_view(), name='movie_list'),
    path('movie/<int:pk>/', views.MovieDetailView.as_view(), name='movies_detail'),
    path('person/<int:pk>/', views.PersonDetailView.as_view(), name='person_detail'),
    path('movie/<int:pk>/set-status/<str:status>/', views.SetTitleStatusView.as_view(), name='set_status'),
    path('movie/<int:pk>/review/', views.AddReviewView.as_view(), name='add_review'),
    path('review/<int:pk>/delete/', views.DeleteReviewView.as_view(), name='delete_review'),
    path('add/', views.AddTitleView.as_view(), name='add_title'),
]
