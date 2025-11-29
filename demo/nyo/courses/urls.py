from django.urls import path
from . import views

urlpatterns = [
    path('', views.courses, name='home'),
    path('register/', views.register, name='register'),
    path('profile/', views.profile, name='profile'),
    path('courses/', views.courses, name='courses'),
    path('course/<int:course_id>/', views.course_lessons, name='course_lessons'),
    path('lesson/<int:lesson_id>/', views.lesson_problems, name='lesson_problems'),
    path('problem/<int:problem_id>/', views.problem_detail, name='problem_detail'),
    path('problem/<int:problem_id>/history/', views.solution_history, name='solution_history'),
    path('leaderboard/', views.leaderboard, name='global_leaderboard'),
    path('leaderboard/<int:course_id>/', views.leaderboard, name='course_leaderboard'),
]