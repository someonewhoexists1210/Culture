from django.contrib import admin
from .models import *
from django.contrib.auth.admin import UserAdmin

class LibraryObjectAdmin(admin.ModelAdmin):
    model = LibraryObject
    list_display = [field.name for field in LibraryObject._meta.fields]
    readonly_fields = ['created_at', 'updated_at']
    list_filter = ('status', 'category', 'era', 'region', 'style')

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

admin.site.register(CustomUser, CustomUserAdmin)
admin.site.register(LibraryCategory)
admin.site.register(LibraryObject, LibraryObjectAdmin)
admin.site.register(UploadedFile)
admin.site.register(Conversation)
admin.site.register(Message)