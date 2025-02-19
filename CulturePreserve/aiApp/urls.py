from django.urls import path
from . import views


app_name = 'aiApp'
urlpatterns = [
    path('process_uploaded_files/<int:content_id>/', views.process_uploaded_files, name='process_uploaded_files'),
    path('generate_combined_explanation/<int:content_id>/', views.generate_combined_explanation, name='generate_combined_explanation'),
    path('chatbot/', views.conversation, name='message'),
]