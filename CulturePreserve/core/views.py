from rest_framework.views import APIView
from rest_framework.generics import ListAPIView, RetrieveAPIView, CreateAPIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticatedOrReadOnly, IsAuthenticated
from rest_framework.exceptions import NotFound
from rest_framework import status

from django.shortcuts import get_object_or_404
from django.urls import reverse_lazy

from .filters import LibraryObjectFilter
from .serializers import *
from .models import LibraryObject

from django_filters.rest_framework import DjangoFilterBackend
import requests

from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import get_user_model

User = get_user_model()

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
    queryset = LibraryObject.objects.filter(status='APPROVED').order_by('-views')
    serializer_class = LibraryObjectSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_class = LibraryObjectFilter

class DetailObject(RetrieveAPIView):
    queryset = LibraryObject.objects.all()
    serializer_class = LibraryObjectSerializer
    lookup_field = 'uniqueID'
    permission_classes = [IsAuthenticatedOrReadOnly]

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
    permission_classes = []

    def perform_create(self, serializer):
        library_object = serializer.save(user=self.request.user)

        files = self.request.FILES.getlist('files')
        for file in files:
            UploadedFile.objects.create(content=library_object, file=file)

        print("Files uploaded successfully.")
        ai_url = self.request.build_absolute_uri(reverse_lazy('aiApp:process_uploaded_files', kwargs={'content_id': library_object.uniqueID}))
        ai_response = requests.get(ai_url)

        if ai_response.status_code != 200:
            if ai_response.status_code == 400:
                library_object.rejected_reason = ai_response.json().get('error', 'Unknown error')
                library_object.status = 'REJECTED'
                library_object.save()
                # You can create a custom response for rejected items if needed
                return Response({'status': 'rejected', 'error': ai_response.json().get('error')}, status=status.HTTP_400_BAD_REQUEST)
            else:
                library_object.status = 'ERRORED'
                library_object.save()
                return Response({'status': 'error', 'message': ai_response.text}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        # If everything is successful
        return Response(LibraryObjectSerializer(library_object).data, status=status.HTTP_201_CREATED)

class StatusView(APIView):
    def get(self, request, id):
        obj = LibraryObject.objects.filter(uniqueID=id).first()
        if not obj:
            raise NotFound("LibraryObject not found.")
        
        serializer = LibraryObjectStatusSerializer(obj)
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
        username = request.data.get("username")
        print(username)
        if not username:
            return Response({"error": "Username is required"}, status=status.HTTP_400_BAD_REQUEST)
        
        user = User.objects.filter(username=username).first()
        if not user:
            return Response({"error": "Invalid username"}, status=status.HTTP_401_UNAUTHORIZED)
        
        refresh = RefreshToken.for_user(user)
        return Response({
            "user_id": user.id,
            "username": user.username,
            "refresh": str(refresh),
            "access": str(refresh.access_token),
        }, status=status.HTTP_200_OK)
    
class IsAuthenticatedView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({"message": "User is authenticated"}, status=status.HTTP_200_OK)
    