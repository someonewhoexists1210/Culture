from rest_framework.views import APIView
from rest_framework.generics import ListAPIView, RetrieveAPIView, CreateAPIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status
from django.contrib.auth import authenticate
from django.shortcuts import get_object_or_404
from .serializers import *
from .models import LibraryObject
from django.db.models import Q
from .aiApp import conversation, conversation_general, generate_combined_explanation
from rest_framework_simplejwt.tokens import RefreshToken
from django.contrib.auth import get_user_model
from django.db.models import Count
from .tasks import async_process_uploaded_files
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework_simplejwt.authentication import JWTAuthentication

User = get_user_model()

class TrendingLibraryObjectsAPIView(ListAPIView):
    serializer_class = TrendingSerializer

    def get_queryset(self):
        return LibraryObject.objects.filter(status='APPROVED').order_by('-views')[:5]

class LibraryObjectFilteredAPIView(ListAPIView):
    serializer_class = LibraryObjectShortSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        queryset = LibraryObject.objects.filter(status='APPROVED')
        query = self.request.GET

        # Get lists from query parameters
        categories = query.getlist('category')
        regions = query.getlist('region')
        
        # Build Q filters
        filters = []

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

        print(f"Final queryset: {queryset}")

        return queryset

class DetailObject(APIView):
    queryset = LibraryObject.objects.all()
    serializer_class = LibraryObjectSerializer
    permission_classes = [IsAuthenticated]

    def get(self, request, id):
        instance = get_object_or_404(LibraryObject, uniqueID=id)

        if request.user.is_authenticated:
            if request.user != instance.user and request.user not in instance.viewers.all():
                instance.viewers.add(request.user)
                instance.views = instance.views + 1
                instance.save(update_fields=['views'])

        serializer = self.serializer_class(instance, context={'request': request})
        explanation = generate_combined_explanation(instance.uniqueID, request.user.age or 30)
        if 'error' in explanation:
            return Response({'error': explanation['error']}, status=status.HTTP_400_BAD_REQUEST)
        data = serializer.data
        data['culturalSummary'] = explanation['Summary']
        return Response(data, status=status.HTTP_200_OK)

class GetConversationMessagesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, content_id=None):
        if content_id != 'all':
            con = Conversation.objects.filter(user=request.user, content=content_id).first()
        else:
            con = Conversation.objects.filter(user=request.user, content=None).first()

        messages = Message.objects.filter(conversation=con).order_by('timestamp') if con else []
        responses = AIResponse.objects.filter(conversation=con).order_by('timestamp') if con else []
        messages_data = MessageSerializer(messages, many=True, context={'request': request}).data
        messages_data = [{'type': 'message', **msg} for msg in messages_data]
        responses_data = ResponseSerializer(responses, many=True, context={'request': request}).data
        responses_data = [{'type': 'response', **resp} for resp in responses_data]
        combined = messages_data + responses_data
        combined_sorted = sorted(combined, key=lambda x: x['timestamp'])
        return Response(combined_sorted)

class LibraryObjectCreateView(CreateAPIView):
    queryset = LibraryObject.objects.all()
    serializer_class = LibraryObjectUploadSerializer
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def create(self, request, *args, **kwargs):
        print('✅ Received upload request')
        print("🔍 request.FILES:", request.FILES)
        print("🔍 request.POST:", request.POST)
        try:
            serializer = self.get_serializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            library_object = serializer.save(user=self.request.user)
        except serializers.ValidationError as e:
            print(e)
            return Response({'status': 'error', 'message': str(e)}, status=status.HTTP_400_BAD_REQUEST)

        async_process_uploaded_files.delay(library_object.uniqueID)

        return Response(LibraryObjectSerializer(library_object, context={'request': request}).data, status=status.HTTP_201_CREATED)

class LoginView(APIView):
    def post(self, request):
        username = request.data.get('username')
        password = request.data.get('password', '')

        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            user = User.objects.create_user(username=username)

        if user.is_superuser:
            user = authenticate(username=username, password=password)
            if user is None:
                return Response({'error': 'Invalid credentials for superuser.'}, status=status.HTTP_401_UNAUTHORIZED)
    
        refresh_token = RefreshToken.for_user(user)
        access_token = str(refresh_token.access_token)

        response = Response({
            'access': access_token,
            'refresh': str(refresh_token),
            'user': {
                'username': user.username,
                'pfp': user.profile_picture.url if user.profile_picture else None,
                'is_superuser': user.is_superuser,
            }
        })

        
        return response
    
class UpdateProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        age = request.data.get('age')
        profile_picture = request.FILES.get('profile_picture')

        if age:
            user.age = age
        if profile_picture:
            if user.profile_picture:
                user.profile_picture.delete(save=False)
            print(f"Profile picture received: {profile_picture.name}")
            user.profile_picture = profile_picture

        user.save()

        return Response({
            "age": user.age,
            'profile_picture': user.profile_picture.url if user.profile_picture else None
        }, status=status.HTTP_200_OK)
    
class LikeLibraryObjectView(APIView):
    permission_classes = [IsAuthenticated]
    def post(self, request, uniqueID):
        library_object = get_object_or_404(LibraryObject, uniqueID=uniqueID)

        if request.user in library_object.liked.all():
            library_object.liked.remove(request.user)
            liked = False
        else:
            library_object.liked.add(request.user)
            liked = True

        return Response({
            'liked': liked,
            'likes_count': library_object.liked.count()
        }, status=status.HTTP_200_OK)

class UserProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user

        liked_objects = user.liked_objects.all().order_by('-created_at')
        liked_objects_data = LikedItemSerializer(liked_objects, many=True, context={'request': request}).data
        contributions = LibraryObject.objects.filter(user=user).order_by('-created_at')
        contributions_data = ContributionSerializer(contributions, many=True, context={'request': request}).data
    
        return Response({
            "username": user.username,
            "age": user.age,
            "profile_picture": user.profile_picture.url if user.profile_picture else None,
            "liked_objects": liked_objects_data,
            "contributions": contributions_data,
            "is_superuser": user.is_superuser,
        }, status=status.HTTP_200_OK)
    
class IsAuthenticatedView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({"message": "User is authenticated", 'username': request.user.username}, status=status.HTTP_200_OK)
    
class DiscussionListView(ListAPIView):
    queryset = Discussion.objects.all().annotate(
        last_comment_date=models.Max('comments__date_created')
    ).order_by(
        models.F('last_comment_date').desc(nulls_last=True),
        '-date_created'
    )
    serializer_class = DiscussionShortSerializer
    permission_classes = [IsAuthenticated]

class DiscussionDetailView(RetrieveAPIView):
    queryset = Discussion.objects.all()
    serializer_class = DiscussionSerializer
    permission_classes = [IsAuthenticated]
    lookup_field = 'id'

class CommentCreateView(CreateAPIView):
    queryset = Comment.objects.all()
    serializer_class = CommentSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        discussion_id = self.request.data.get('discussion')
        # parent_id = self.request.data.get('parent')
        # if parent_id == 0:
        #     parent_id = None

        
        serializer.save(
            user=self.request.user,
            discussion_id=discussion_id,
            # parent_id=parent_id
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
            if user in discussion.upvotes.all():
                discussion.upvotes.remove(user)
            else:
                if user in discussion.downvotes.all():
                    discussion.downvotes.remove(user)
                discussion.upvotes.add(user)
        elif action == 'downvote':
            if user in discussion.downvotes.all():
                discussion.downvotes.remove(user)
            else:
                if user in discussion.upvotes.all():
                    discussion.upvotes.remove(user)
                discussion.downvotes.add(user)
        else:
            return Response({'error': 'Invalid action'}, status=status.HTTP_400_BAD_REQUEST)

        return Response({
            'upvotes': discussion.upvotes.count(),
            'downvotes': discussion.downvotes.count()
        }, status=status.HTTP_200_OK)

class ConverseAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        print(request.data)
        if not request.data.get("content_id"):
            question = request.data.get('question', '').strip()

            if not question:
                return Response({"error": "Question is required."}, status=status.HTTP_400_BAD_REQUEST)

            me, an, answer = conversation_general(question, request.user)
            print(f"Generated answer: {answer}")
            if 'error' in answer:
                return Response({"error": answer['error']}, status=status.HTTP_400_BAD_REQUEST)
            me.save()
            an.save()
            me_data = MessageSerializer(me, context={'request': request}).data
            an_data = ResponseSerializer(an, context={'request': request}).data

            return Response({
                "message": me_data,
                "response": an_data
            }, status=status.HTTP_201_CREATED)


        content_id = request.data.get("content_id")
        question = request.data.get("question", "").strip()
        if not question:
            return Response({"error": "Question is required."}, status=status.HTTP_400_BAD_REQUEST)

        me, an, answer = conversation(content_id, question, request.user)
        me_data = MessageSerializer(me, context={'request': request}).data
        an_data = ResponseSerializer(an, context={'request': request}).data

        me.save()
        an.save()

        return Response({
            "message": me_data,
            "response": an_data
        }, status=status.HTTP_201_CREATED)
        
class Categories(ListAPIView):
    # permission_classes = [IsAuthenticated]

    def get(self, request, *args, **kwargs):
        print("Headers:", dict(request.headers))  # Log all headers
        try:
            user, token = JWTAuthentication().authenticate(request)
        except Exception as e:
            return Response({"msg": "fail", "error": str(e)}, status=401)
        queryset = LibraryObject.objects.filter(status="APPROVED").values_list('category', flat=True).distinct()
        queryset = LibraryObject.objects.filter(status="APPROVED").values('category').annotate(count=Count('uniqueID')).order_by('-count')
        queryset = [{'name': item['category'], 'count': item['count']} for item in queryset]
        return Response(list(queryset))
