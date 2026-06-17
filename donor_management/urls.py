from django.contrib.auth.views import LoginView, LogoutView
from django.urls import path

from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path(
        'login/',
        LoginView.as_view(template_name='registration/login.html'),
        name='login',
    ),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('donors/', views.donor_list_view, name='donors'),
    path('donors/add/', views.donor_create_view, name='donor_create'),
    path('donors/<int:donor_id>/update/', views.donor_update_view, name='donor_update'),
    path('donors/<int:donor_id>/delete/', views.donor_delete_view, name='donor_delete'),
    path('donations/', views.donation_list_view, name='donation_list'),
    path('donations/add/', views.donation_create_view, name='donation_create'),
    path('donations/<int:donation_id>/process/', views.donation_process_view, name='donation_process'),
    path('requests/', views.blood_requests_view, name='requests'),
    path('requests/add/', views.blood_request_create_view, name='blood_request_create'),
    path(
        'requests/<int:request_id>/status/<str:status>/',
        views.blood_request_status_view,
        name='blood_request_status',
    ),
    path('requests/<int:request_id>/delete/', views.blood_request_delete_view, name='blood_request_delete'),
    path('stock/', views.stock_list_view, name='stock'),
    path('stock/add/', views.stock_create_view, name='stock_create'),
    path('stock/<int:stock_id>/update/', views.stock_update_view, name='stock_update'),
    path('stock/<int:stock_id>/delete/', views.stock_delete_view, name='stock_delete'),
    path('patients/', views.patient_list_view, name='patients'),
    path('patients/add/', views.patient_create_view, name='patient_create'),
    path('patients/<int:patient_id>/update/', views.patient_update_view, name='patient_update'),
    path('patients/<int:patient_id>/delete/', views.patient_delete_view, name='patient_delete'),
    path('history/', views.history_view, name='history'),
]
