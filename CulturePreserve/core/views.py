from rest_framework.views import APIView
from rest_framework.generics import ListAPIView, RetrieveAPIView, CreateAPIView, ListCreateAPIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticatedOrReadOnly, IsAuthenticated
from rest_framework import status
from django.contrib.auth import authenticate
from django.shortcuts import get_object_or_404
from django.urls import reverse_lazy

from .serializers import *
from .models import LibraryObject
from django.db.models import Q
import requests

from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import get_user_model

User = get_user_model()

class LibraryCategoryView(ListAPIView):
    queryset = LibraryCategory.objects.all()
    serializer_class = LibraryCategorySerializer

class TrendingLibraryObjectsAPIView(ListAPIView):
    serializer_class = TrendingSerializer

    def get_queryset(self):
        return LibraryObject.objects.filter(status='APPROVED').order_by('-views')[:5]

class SearchLibraryObjectsAPIView(ListAPIView):
    serializer_class = TrendingSerializer

    def get_queryset(self):
        query = self.request.query_params.get('query', '')
        print(query)
        if not query:
            return LibraryObject.objects.none()
        return LibraryObject.objects.filter(title__startswith = query, status='APPROVED').order_by('-views')[:5]

class LibraryObjectFilteredAPIView(ListAPIView):
    serializer_class = LibraryObjectSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = LibraryObject.objects.all()
        query = self.request.GET

        # Get lists from query parameters
        eras = query.getlist('era')
        styles = query.getlist('style')
        categories = query.getlist('category')
        regions = query.getlist('region')

        # Build Q filters
        filters = []

        if eras:
            era_q = Q()
            for e in eras:
                era_q |= Q(era__iexact=e)
            filters.append(era_q)

        if styles:
            style_q = Q()
            for s in styles:
                style_q |= Q(style__iexact=s)
            filters.append(style_q)

        if categories:
            category_q = Q()
            for c in categories:
                category_q |= Q(category__iexact=c)
            filters.append(category_q)

        if regions:
            region_q = Q()
            for r in regions:
                region_q |= Q(region__iexact=r)
            filters.append(region_q)

        # Combine all with AND
        if filters:
            final_filter = filters[0]
            for f in filters[1:]:
                final_filter &= f
            queryset = queryset.filter(final_filter)

        return queryset

class DetailObject(RetrieveAPIView):
    queryset = LibraryObject.objects.all()
    serializer_class = LibraryObjectSerializer
    lookup_field = 'uniqueID'
    permission_classes = [IsAuthenticated]

    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()

        if request.user.is_authenticated:
            if request.user != instance.user and request.user not in instance.viewers.all():
                instance.viewers.add(request.user)
                instance.views = instance.views + 1
                instance.save(update_fields=['views'])

        return super().retrieve(request, *args, **kwargs)
    
class ConversationMessagesView(ListAPIView):
    serializer_class = MessageSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        conversation_id = self.kwargs.get('id')

        if conversation_id == 'all':
            conversation = Conversation.objects.filter(user=user, content=None).first()
        else:
            obj = get_object_or_404(LibraryObject, uniqueID=conversation_id)
            conversation = Conversation.objects.filter(user=user, content=obj).first()

        if conversation:
            return Message.objects.filter(conversation=conversation)
        return Message.objects.none()

class LibraryObjectCreateView(CreateAPIView):
    queryset = LibraryObject.objects.all()
    serializer_class = LibraryObjectUploadSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        library_object = serializer.save(user=self.request.user)

        ai_url = self.request.build_absolute_uri(
            reverse_lazy('aiApp:process_uploaded_files', kwargs={'content_id': library_object.uniqueID})
        )
        ai_response = requests.get(ai_url)

        if ai_response.status_code != 200:
            if ai_response.status_code == 400:
                library_object.rejected_reason = ai_response.json().get('error', 'Unknown error')
                library_object.status = 'REJECTED'
                library_object.save()
                return Response({'status': 'rejected', 'error': ai_response.json().get('error')}, status=status.HTTP_400_BAD_REQUEST)
            else:
                library_object.status = 'ERRORED'
                library_object.save()
                return Response({'status': 'error', 'message': ai_response.text}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        # If everything is successful
        return Response(LibraryObjectSerializer(library_object).data, status=status.HTTP_201_CREATED)

class StatusView(APIView):
    serializer_class = LibraryObjectStatusSerializer
    permission_classes = [IsAuthenticated]
    def get(self, request, id):
        library_object = get_object_or_404(LibraryObject, uniqueID=id)
        serializer = self.serializer_class(library_object)
        return Response(serializer.data)
    
class RegisterView(APIView):
    def post(self, request):
        username = request.data.get("username")
        age = request.data.get("age")
        
        if not username or not age:
            return Response({"error": "Username and Age are required"}, status=status.HTTP_400_BAD_REQUEST)
        
        if User.objects.filter(username=username).exists():
            return Response({"error": "Username already taken"}, status=status.HTTP_400_BAD_REQUEST)
        
        user = User.objects.create_user(username=username, age=age)
        refresh = RefreshToken.for_user(user)
        
        return Response({
            "user_id": user.id,
            "username": user.username,
            "refresh": str(refresh),
            "access": str(refresh.access_token),
        }, status=status.HTTP_201_CREATED)

class LoginView(APIView):
    def post(self, request):
        username = request.data.get('username')
        password = request.data.get('password', '')

        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            return Response({'error': 'User not found.'}, status=status.HTTP_404_NOT_FOUND)

        if user.is_superuser:
            user = authenticate(username=username, password=password)
            if user is None:
                return Response({'error': 'Invalid credentials for superuser.'}, status=status.HTTP_401_UNAUTHORIZED)

        refresh = RefreshToken.for_user(user)
        return Response({
            'refresh': str(refresh),
            'access': str(refresh.access_token),
            'user': {
                'username': user.username,
                'is_superuser': user.is_superuser,
            }
        })
    
class IsAuthenticatedView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({"message": "User is authenticated", 'username': request.user.username}, status=status.HTTP_200_OK)
    
class DiscussionListCreateView(ListCreateAPIView):
    queryset = Discussion.objects.all().order_by('-date_created')
    serializer_class = DiscussionShortSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

class DiscussionDetailView(RetrieveAPIView):
    queryset = Discussion.objects.all()
    serializer_class = DiscussionSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    lookup_field = 'id'

class CommentCreateView(CreateAPIView):
    queryset = Comment.objects.all()
    serializer_class = CommentSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        discussion_id = self.request.data.get('discussion')
        parent_id = self.request.data.get('parent')
        if parent_id == 0:
            parent_id = None

        
        serializer.save(
            user=self.request.user,
            discussion_id=discussion_id,
            parent_id=parent_id
        )
        
class UpvoteDownvoteView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, discussion_id):
        action = request.data.get('action')
        user = request.user

        try:
            discussion = Discussion.objects.get(id=discussion_id)
        except Discussion.DoesNotExist:
            return Response({'error': 'Discussion not found'}, status=status.HTTP_404_NOT_FOUND)

        if action == 'upvote':
            discussion.downvotes.remove(user)
            discussion.upvotes.add(user)
        elif action == 'downvote':
            discussion.upvotes.remove(user)
            discussion.downvotes.add(user)
        else:
            return Response({'error': 'Invalid action'}, status=status.HTTP_400_BAD_REQUEST)

        return Response({
            'upvotes': discussion.upvotes.count(),
            'downvotes': discussion.downvotes.count()
        }, status=status.HTTP_200_OK)
