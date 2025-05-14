# serializers.py
from rest_framework import serializers
from .models import *

class TrendingSerializer(serializers.ModelSerializer):
    class Meta:
        model = LibraryObject
        fields = ['title', 'uniqueID']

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
        fields = ['title', 'description', 'category', 'era', 'region', 'style', 'thumbnail', 'author', 'files']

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

class LibraryObjectStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = LibraryObject
        fields = ['status', 'rejected_reason']
