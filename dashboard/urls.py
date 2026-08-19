from django.urls import path
from . import views

urlpatterns = [
    # Auth
    path('login/', views.inspector_login, name='inspector_login'),
    path('logout/', views.inspector_logout, name='inspector_logout'),

    # Main pages
    path('', views.dashboard_home, name='dashboard_home'),
    path('establishment/<int:pk>/', views.establishment_detail, name='establishment_detail'),
    path('upload/', views.upload_inspection, name='upload_inspection'),
    path('about/', views.about, name='about'),
]
