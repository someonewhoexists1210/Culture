from django.urls import path
from .views import *
from rest_framework_simplejwt.views import TokenRefreshView


urlpatterns = [
    path('api/trending/', TrendingLibraryObjectsAPIView.as_view(), name='api-trending'),
    path('api/library/', LibraryObjectFilteredAPIView.as_view(), name='api-library'),
    path('api/library/<str:id>/', DetailObject.as_view(), name='api-library-detail'),
    path('api/conversation/<str:content_id>/', GetConversationMessagesView.as_view(), name='api-conversation-messages'),
    path('api/upload/', LibraryObjectCreateView.as_view(), name='api-library-upload'),
    path('api/login/', LoginView.as_view(), name='login'),
    path('api/profile/', UserProfileView.as_view(), name='user-profile'),
    path('api/update-profile/', UpdateProfileView.as_view(), name='update-profile'),
    path('api/like/<str:uniqueID>/', LikeLibraryObjectView.as_view(), name='like-library-object'),
    path('api/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('api/auth/', IsAuthenticatedView.as_view(), name='auth'),
    path('api/discussions/', DiscussionListView.as_view(), name='discussion-list-create'),
    path('api/discussions/<int:id>/', DiscussionDetailView.as_view(), name='discussion-detail'),
    path('api/comments/', CommentCreateView.as_view(), name='comment-create'),
    path('api/discussions/<int:discussion_id>/vote/', UpvoteDownvoteView.as_view(), name='discussion-vote'),
    path('api/conversations/', ConverseAPIView.as_view(), name='conversation-list-create'),
    path('api/categories/', Categories.as_view(), name='category-list'),
]
