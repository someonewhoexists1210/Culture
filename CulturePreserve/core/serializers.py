# serializers.py
from rest_framework import serializers
from .models import *

class TrendingSerializer(serializers.ModelSerializer):
    class Meta:
        model = LibraryObject
        fields = ['title', 'uniqueID']

class MetadataSerializer(serializers.ModelSerializer):
    class Meta:
        model = Metadata
        exclude = ["content", "id"]

class LibraryObjectSerializer(serializers.ModelSerializer):
    has_liked = serializers.SerializerMethodField()
    metadata = serializers.SerializerMethodField()

    class Meta:
        model = LibraryObject
        fields = ["uniqueID", "title", "thumbnail", "category", "description", "region", "metadata", "has_liked",]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields.pop('viewers', None)

    def get_has_liked(self, obj):
        user = self.context.get('request').user
        if user.is_authenticated:
            return obj.liked.filter(id=user.id).exists()
        return False
    
    def get_metadata(self, obj):
        metadata = Metadata.objects.filter(content=obj).first()
        if metadata:
            return MetadataSerializer(metadata).data
        return None
    
class LikedItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = LibraryObject
        fields = ['uniqueID', 'title', 'thumbnail']

class ContributionSerializer(serializers.ModelSerializer):
    class Meta:
        model = LibraryObject
        fields = ['uniqueID', 'title', 'status']

class LibraryObjectShortSerializer(serializers.ModelSerializer):
    class Meta:
        model = LibraryObject
        fields = ['uniqueID', "title", 'description', 'thumbnail']

class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = ['id', 'message', 'timestamp']

class ResponseSerializer(serializers.ModelSerializer):
    class Meta:
        model = AIResponse
        fields = ['id', 'response', 'timestamp']

class LibraryObjectUploadSerializer(serializers.ModelSerializer):
    class Meta:
        model = LibraryObject
        fields = ['uniqueID', 'title', 'description', 'category', 'region', 'thumbnail']

    def validate_thumbnail(self, value):
        valid_mime_types = ['image/jpeg', 'image/png', 'image/webp']
        if hasattr(value, 'content_type') and value.content_type not in valid_mime_types:
            raise serializers.ValidationError("Only JPEG, PNG, or WEBP images are allowed.")
        return value

class LibraryObjectStatusSerializer(serializers.ModelSerializer):
    status = serializers.ChoiceField(choices=LibraryObject.STATUS_CHOICES)
    rejected_reason = serializers.CharField(required=False, allow_blank=True)

    class Meta:
        model = LibraryObject
        fields = ['status', 'rejected_reason']

# class RecursiveCommentSerializer(serializers.ModelSerializer):
#     replies = serializers.SerializerMethodField()
#     user = serializers.StringRelatedField(read_only=True)

#     class Meta:
#         model = Comment
#         fields = ['id', 'user', 'text', 'date_created', 'replies']

#     def get_replies(self, obj):
#         return RecursiveCommentSerializer(obj.replies.all(), many=True).data

class CommentSerializer(serializers.ModelSerializer):
    # replies = serializers.SerializerMethodField()
    isUser = serializers.SerializerMethodField()
    username = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = ['id', 'username', 'isUser', 'text', 'date_created']

    def get_username(self, obj):
        return obj.user.username if obj.user else None

    # def get_replies(self, obj):
    #     children = obj.replies.all()
    #     return RecursiveCommentSerializer(children, many=True).data

    def get_isUser(self, obj):
        request = self.context.get('request', None)
        user = getattr(request, 'user', None)
        if user and user.is_authenticated:
            return obj.user.id == user.id
        return False

class DiscussionSerializer(serializers.ModelSerializer):
    comments = CommentSerializer(many=True, read_only=True)

    class Meta:
        model = Discussion
        fields = [
            'id', 'title', 'text','comments',
        ]

    # def get_replies(self, obj):
    #     children = obj.replies.all()
    #     return RecursiveCommentSerializer(children, many=True).data

class DiscussionShortSerializer(serializers.ModelSerializer):
    has_upvoted = serializers.SerializerMethodField()
    has_downvoted = serializers.SerializerMethodField()
    upvote_count = serializers.IntegerField(read_only=True)
    downvote_count = serializers.IntegerField(read_only=True)
    total_comments = serializers.IntegerField(read_only=True)

    class Meta:
        model = Discussion
        fields = [
            'id', 'title', 'text', 'upvote_count', 'downvote_count', 'total_comments', 'has_upvoted', 'has_downvoted'
        ]

    def get_has_upvoted(self, obj):
        user = self.context.get('request').user
        if user.is_authenticated:
            return obj.upvotes.filter(id=user.id).exists()
        return False
    
    def get_has_downvoted(self, obj):
        user = self.context.get('request').user
        if user.is_authenticated:
            return obj.downvotes.filter(id=user.id).exists()
        return False
    