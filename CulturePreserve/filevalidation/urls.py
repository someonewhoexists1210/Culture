from django.urls import path
from . import views

app_name = 'filevalidation'
urlpatterns = [
    path('validate/', views.upload_and_check_similarity, name='validate_file'),
]