# serializers.py
from rest_framework import serializers
from .models import *

class TrendingSerializer(serializers.ModelSerializer):
    class Meta:
        model = LibraryObject
        fields = ['title', 'uniqueID']

class LibraryCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = LibraryCategory
        fields = ['id', 'name', 'description']

class LibraryObjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = LibraryObject
        fields = '__all__'

class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = ['message', 'ai_response', 'timestamp']


class LibraryObjectUploadSerializer(serializers.ModelSerializer):
    files = serializers.ListField(
        child=serializers.FileField(), write_only=True
    )

    class Meta:
        model = LibraryObject
        fields = ['uniqueID', 'title', 'description', 'category', 'era', 'region', 'style', 'thumbnail', 'author', 'files']

    def validate_thumbnail(self, value):
        valid_mime_types = ['image/jpeg', 'image/png', 'image/webp']
        if hasattr(value, 'content_type') and value.content_type not in valid_mime_types:
            raise serializers.ValidationError("Only JPEG, PNG, or WEBP images are allowed.")
        return value

    def create(self, validated_data):
        files_data = validated_data.pop('files')  # Prevents default behavior
        library_object = LibraryObject.objects.create(**validated_data)

        for file in files_data:
            UploadedFile.objects.create(content=library_object, file=file)

        return library_object
    
class RejectDetailSerializer(serializers.ModelSerializer):
    file_name = serializers.CharField(source='file.file_name', read_only=True)

    class Meta:
        model = RejectDetail
        fields = ['id', 'file', 'file_name', 'reason', 'created_at']

class LibraryObjectStatusSerializer(serializers.ModelSerializer):
    status = serializers.ChoiceField(choices=LibraryObject.STATUS_CHOICES)
    rejected_reason = serializers.CharField(required=False, allow_blank=True)
    reject_details = RejectDetailSerializer(many=True, read_only=True)

    class Meta:
        model = LibraryObject
        fields = ['status', 'rejected_reason', 'reject_details']


class RecursiveCommentSerializer(serializers.ModelSerializer):
    replies = serializers.SerializerMethodField()
    user = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = Comment
        fields = ['id', 'user', 'text', 'date_created', 'replies']

    def get_replies(self, obj):
        return RecursiveCommentSerializer(obj.replies.all(), many=True).data

class CommentSerializer(serializers.ModelSerializer):
    user = serializers.StringRelatedField(read_only=True)
    replies = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = ['id', 'user', 'text', 'date_created', 'parent', 'replies']

    def get_replies(self, obj):
        children = obj.replies.all()
        return RecursiveCommentSerializer(children, many=True).data

class DiscussionSerializer(serializers.ModelSerializer):
    user = serializers.StringRelatedField(read_only=True)
    last_comment = CommentSerializer(read_only=True)
    upvote_count = serializers.IntegerField(read_only=True)
    downvote_count = serializers.IntegerField(read_only=True)
    total_comments = serializers.IntegerField(read_only=True)
    comments = serializers.SerializerMethodField()  # FIXED

    class Meta:
        model = Discussion
        fields = [
            'id', 'user', 'title', 'text', 'date_created',
            'upvote_count', 'downvote_count', 'total_comments',
            'last_comment', 'comments'
        ]

    def get_comments(self, obj):
        top_level_comments = obj.comments.filter(parent__isnull=True).order_by('date_created')
        return CommentSerializer(top_level_comments, many=True).data

class DiscussionShortSerializer(serializers.ModelSerializer):
    user = serializers.StringRelatedField(read_only=True)
    last_comment_time = serializers.SerializerMethodField()
    upvote_count = serializers.IntegerField(read_only=True)
    downvote_count = serializers.IntegerField(read_only=True)
    total_comments = serializers.IntegerField(read_only=True)

    class Meta:
        model = Discussion
        fields = [
            'id', 'user', 'title', 'text', 'date_created',
            'upvote_count', 'downvote_count', 'total_comments',
            'last_comment_time'
        ]

    def get_last_comment_time(self, obj):
        last_comment = obj.last_comment
        if last_comment:
            return last_comment.date_created
        return None
    