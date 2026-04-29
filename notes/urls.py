from django.urls import path
from . import views

app_name = 'notes'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('verify-email/<uuid:token>/', views.verify_email, name='verify_email'),
    path('password-reset/', views.password_reset_request, name='password_reset_request'),
    path('password-reset/<uuid:token>/', views.password_reset_confirm, name='password_reset_confirm'),
    path('resend-verification/', views.resend_verification, name='resend_verification'),
    path('notes/', views.note_list, name='note_list'),
    path('notes/<int:pk>/', views.note_detail, name='note_detail'),
    path('notes/create/', views.note_create, name='note_create'),
    path('notes/<int:pk>/edit/', views.note_edit, name='note_edit'),
    path('notes/<int:pk>/delete/', views.note_delete, name='note_delete'),
    path('notes/<int:pk>/share/', views.note_share, name='note_share'),
    path('shared/<uuid:share_uuid>/', views.note_shared, name='note_shared'),
    path('categories/', views.category_list, name='category_list'),
    path('categories/create/', views.category_create, name='category_create'),
    path('categories/<int:pk>/edit/', views.category_edit, name='category_edit'),
    path('categories/<int:pk>/delete/', views.category_delete, name='category_delete'),
    path('tags/', views.tag_list, name='tag_list'),
    path('tags/create/', views.tag_create, name='tag_create'),
    path('tags/<int:pk>/edit/', views.tag_edit, name='tag_edit'),
    path('tags/<int:pk>/delete/', views.tag_delete, name='tag_delete'),
    path('study-plans/', views.study_plan_list, name='study_plan_list'),
    path('study-plans/<int:pk>/', views.study_plan_detail, name='study_plan_detail'),
    path('study-plans/create/', views.study_plan_create, name='study_plan_create'),
    path('study-plans/<int:pk>/edit/', views.study_plan_edit, name='study_plan_edit'),
    path('study-plans/<int:pk>/delete/', views.study_plan_delete, name='study_plan_delete'),
    path('study-plans/<int:pk>/progress/', views.study_plan_update_progress, name='study_plan_update_progress'),
    path('search/', views.search_notes, name='search'),
]
