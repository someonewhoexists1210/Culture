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
    list_filter = ('status', 'category', 'era', 'region', 'style')

    def delete_model(self, request, obj):
        print('Deleting model')
        folder_path = os.path.join('media', 'library', 'objects', str(obj.uniqueID))
        if os.path.exists(folder_path):
            print('Deleting folder')
            shutil.rmtree(folder_path)
        obj.delete() 

    def delete_queryset(self, request, queryset):
        print('Deleting queryset')
        for obj in queryset:
            folder_path = os.path.join(settings.MEDIA_ROOT, 'library', 'objects', str(obj.uniqueID))
            
            if os.path.exists(folder_path):
                print(f'Deleting folder for queryset: {folder_path}')
                print('Deleting folder for queryset')
                shutil.rmtree(folder_path)

            obj.delete()


        return super().delete_queryset(request, queryset)

# Register your models here.
class CustomUserAdmin(UserAdmin):
    model = CustomUser

    # Define only the fields that exist in CustomUser
    list_display = ('username', 'age', 'is_staff', 'is_superuser')  # Adjust as needed
    fieldsets = (
        (None, {'fields': ('username', 'age', 'is_staff', 'is_superuser')}),  
    )
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'age', 'is_staff', 'is_superuser')}
        ),
    )
    search_fields = ('username',)
    ordering = ('username',)

class MessageAdmin(admin.ModelAdmin):
    list_filter = ('conversation', )

admin.site.register(CustomUser, CustomUserAdmin)
admin.site.register(LibraryCategory)
admin.site.register(LibraryObject, LibraryObjectAdmin)
admin.site.register(UploadedFile)
admin.site.register(Conversation)
admin.site.register(Message, MessageAdmin)
admin.site.register(RejectDetail)
admin.site.register(Summary)