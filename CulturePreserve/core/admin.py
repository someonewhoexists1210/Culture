from django.conf import settings
from django.contrib import admin
from .models import *
from django.contrib.auth.admin import UserAdmin
import shutil
import os

class LibraryObjectAdmin(admin.ModelAdmin):
    model = LibraryObject
    list_display = [field.name for field in LibraryObject._meta.fields]
    readonly_fields = ['created_at', 'updated_at']
    list_filter = ('status', 'category', 'region')

    def delete_model(self, request, obj):
        folder_path = os.path.join('media', 'library', 'objects', str(obj.uniqueID))
        if os.path.exists(folder_path):
            shutil.rmtree(folder_path, ignore_errors=True)
        obj.delete() 

    def delete_queryset(self, request, queryset):
        for obj in queryset:
            folder_path = os.path.join(settings.MEDIA_ROOT, 'library', 'objects', str(obj.uniqueID))
            
            if os.path.exists(folder_path):
                print(f'Deleting folder for queryset: {folder_path}')
                print('Deleting folder for queryset')
                shutil.rmtree(folder_path, ignore_errors=True)

            obj.delete()


        return super().delete_queryset(request, queryset)

class CustomUserAdmin(UserAdmin):
    model = CustomUser

    # Define only the fields that exist in CustomUser
    list_display = ('username', 'age', 'is_staff', 'is_superuser', 'profile_picture')  # Adjust as needed
    fieldsets = (
        (None, {'fields': ('username', 'age', 'is_staff', 'is_superuser', 'profile_picture')}),  
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'age', 'is_staff', 'is_superuser', 'profile_picture') 
            }
        ),
    )
    search_fields = ('username',)
    ordering = ('username',)

class MessageAdmin(admin.ModelAdmin):
    list_display = ('id', 'conversation', 'timestamp', 'message', 'conversation_user')

    def conversation_user(self, obj):
        return obj.conversation.user.username
    
    conversation_user.short_description = 'User'
    list_filter = ('timestamp', 'conversation')
    search_fields = ('conversation',)

class AiResponseAdmin(admin.ModelAdmin):
    list_display = ('id', 'conversation', 'timestamp')
    list_filter = ('timestamp', 'conversation')
    search_fields = ('conversation',)

admin.site.register(CustomUser, CustomUserAdmin)
admin.site.register(LibraryObject, LibraryObjectAdmin)
admin.site.register(Conversation)
admin.site.register(Message, MessageAdmin)
admin.site.register(AIResponse, AiResponseAdmin)
admin.site.register(Summary)
admin.site.register(Discussion)
admin.site.register(Comment)
admin.site.register(Metadata)