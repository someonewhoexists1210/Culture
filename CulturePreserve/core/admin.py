from django.contrib import admin
from .models import *

class LibraryObjectAdmin(admin.ModelAdmin):
    list_display = [field.name for field in LibraryObject._meta.fields]
    readonly_fields = ['created_at', 'updated_at']

    

class LibraryObjectFileAdmin(admin.ModelAdmin):
    list_display = [field.name for field in LibraryObjectFile._meta.fields]
    readonly_fields = ['upload_at']

# Register your models here.
admin.site.register(LibraryCategory)
admin.site.register(LibraryObject, LibraryObjectAdmin)
admin.site.register(LibraryObjectFile, LibraryObjectFileAdmin)
admin.site.register(CustomUser)
