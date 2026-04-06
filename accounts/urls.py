from django.urls import path
from . import views

app_name = 'accounts' # Crucial for the 'accounts:login' tag to work

urlpatterns = [
    path('login/', views.login_view, name='login'), # Better to have 'login/' than just ''
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),
]