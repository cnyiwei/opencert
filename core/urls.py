from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('', views.public_index, name='public_index'),
    path('org/<int:org_id>/', views.org_detail, name='org_detail'),
    
    # Auth
    path('register/', views.register, name='register'),
    path('login/', auth_views.LoginView.as_view(template_name='registration/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='/'), name='logout'),
    
    # Dashboard
    path('dashboard/', views.dashboard_home, name='dashboard_home'),
]
