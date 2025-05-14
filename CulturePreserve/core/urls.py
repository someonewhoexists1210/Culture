from django.urls import path
from .views import *
from rest_framework_simplejwt.views import TokenRefreshView

urlpatterns = [
    path('api/trending/', TrendingLibraryObjectsAPIView.as_view(), name='api-trending'),
    path('api/search/', SearchLibraryObjectsAPIView.as_view(), name='api-search'),
    path('api/library/', LibraryObjectFilteredAPIView.as_view(), name='api-library'),
    path('api/library/<str:uniqueID>/', DetailObject.as_view(), name='api-library-detail'),
    path('api/conversation/<str:id>/', ConversationMessagesView.as_view(), name='api-conversation-messages'),
    path('api/upload/', LibraryObjectCreateView.as_view(), name='api-library-upload'),
    path('api/status/<str:id>/', StatusView.as_view(), name='api-library-status'),
    path('api/register/', RegisterView.as_view(), name='register'),
    path('api/login/', LoginView.as_view(), name='login'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/auth/', IsAuthenticatedView.as_view(), name='auth'),

]
