from django.urls import path
from . import views

app_name = 'admin_dashboard'

urlpatterns = [
    # Dashboard home
    path('', views.dashboard, name='dashboard'),
    
    # Generic CRUD patterns for any model
    path('<str:model_name>/', views.model_list, name='model_list'),
    path('<str:model_name>/add/', views.model_add, name='model_add'),
    path('<str:model_name>/<int:pk>/edit/', views.model_edit, name='model_edit'),
    path('<str:model_name>/<int:pk>/delete/', views.model_delete, name='model_delete'),
]