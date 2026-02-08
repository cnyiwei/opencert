from django.urls import path
from . import views

urlpatterns = [
    # Dashboard Actions
    # Template Management
    path('templates/', views.template_list, name='template_list'),
    path('templates/create/', views.template_create, name='template_create'),
    path('templates/<int:template_id>/design/', views.template_design, name='template_design'),
    path('templates/<int:template_id>/edit/', views.template_edit, name='template_edit'),
    path('templates/<int:template_id>/delete/', views.template_delete, name='template_delete'),
    path('api/templates/<int:template_id>/save/', views.save_template_layout, name='save_template_layout'),
    path('api/templates/<int:template_id>/update-bg/', views.update_background_image, name='update_background_image'),

    path('event/create/', views.event_create, name='event_create'),
    path('event/<int:event_id>/', views.event_detail_dashboard, name='event_detail'),
    path('event/<int:event_id>/edit/', views.event_edit, name='event_edit'),
    path('event/<int:event_id>/delete/', views.event_delete, name='event_delete'),
    path('event/download-template/', views.download_csv_template, name='download_csv_template'),
    
    path('certificate/<int:cert_id>/edit/', views.certificate_edit, name='certificate_edit'),
    path('certificate/<int:cert_id>/delete/', views.certificate_delete, name='certificate_delete'),
    
    # Public Actions
    path('event/<int:event_id>/search/', views.certificate_search, name='cert_search'),
    path('verify/<uuid:uuid>/', views.certificate_verify, name='verify_cert'),
    path('download/<uuid:uuid>/', views.download_pdf, name='download_pdf'),
]
