from django.urls import path
from .oldviews import *

app_name = 'core'
urlpatterns = [
    path('', home, name='home'),
    path('library/', libraryhome, name='libraryhome'),
    path('library/<str:pk>/', library, name='library'),
    path('library/detail/<int:pk>/', detail, name='detail'),
    path('library/conversations/<str:id>/', convos, name='convos'),
    path('upload/', upload, name='upload'),
    path('success', success, name='success'),
    path('login/', login, name='login'),
    path('register/', register, name='register'),
    path('logout/', logout, name='logout'),
    path('search/', search, name='search'),
    path('unapproved/<int:id>/', unapproved, name='unsuccessful'),
    path('error/<int:error>/', error, name='error'),
]
