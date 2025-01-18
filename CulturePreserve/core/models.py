import random, os, shutil
from django.db import models
from django.urls import reverse
from django.contrib.auth.models import AbstractUser
from django.db.models.signals import post_delete
from django.dispatch import receiver


def generate_unique_id():
    return random.randint(100000000000000, 999999999999999)

# Create your models here.
class CustomUser(AbstractUser):
    email = models.EmailField(unique=True)
    age = models.IntegerField(null=False, blank=False)

class LibraryCategory(models.Model):
    name = models.CharField(max_length=255)
    description = models.TextField()

    class Meta:
        verbose_name_plural = 'Library Categories'

    def __str__(self):
        return self.name


def library_content_upload(instance, filename):
    return f'library/objects/{instance.object.uniqueID}/content/{filename}'
def library_thumbnail_upload(instance, filename):
    return f'library/objects/{instance.uniqueID}/thumbnail/{filename}'

class LibraryObject(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
    ]
    ERA_CHOICES = [
        ('VEDIC', 'Vedic'),
        ('MEDIEVAL', 'Medieval'),
    ]
    REGION_CHOICES = [
        ('NORTH', 'North'),
        ('SOUTH', 'South'),
    ]
    STYLE_CHOICES = [
        ('MODERN', 'Modern'),
        ('CLASSICAL', 'Classical'),
    ]

    uniqueID = models.IntegerField(default=generate_unique_id, unique=True, primary_key=True)
    title = models.CharField(max_length=255)
    description = models.TextField()

    category = models.ForeignKey(LibraryCategory, on_delete=models.CASCADE)
    era = models.CharField(max_length=10, choices=ERA_CHOICES)
    region = models.CharField(max_length=10, choices=REGION_CHOICES)
    style = models.CharField(max_length=10, choices=STYLE_CHOICES)

    thumbnail = models.ImageField(upload_to=library_thumbnail_upload)
    author = models.CharField(max_length=255)
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    views = models.IntegerField(default=0)

    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')

    class Meta:
        verbose_name_plural = 'Library Objects'

    def delete(self, *args, **kwargs):
        print(self.thumbnail.path)
        if os.path.exists(self.thumbnail.path):
            os.remove(self.thumbnail.path)
        for file in self.files.all():
            print
            if os.path.exists(file.file.path):
                os.remove(file.file.path)
        super().delete(*args, **kwargs)

    def __str__(self):
        return str(self.uniqueID)

    def get_absolute_url(self):
        return reverse('core:detail', kwargs={'pk': self.pk})
    
class LibraryObjectFile(models.Model):
    object = models.ForeignKey(LibraryObject, on_delete=models.CASCADE, related_name='files')
    file = models.FileField(upload_to=library_content_upload)
    upload_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = 'Library Object Files'

    def __str__(self):
        return self.object.title
    
@receiver(post_delete, sender=LibraryObject)
def delete_library_object_folder(sender, instance, **kwargs):    
    folder_path = os.path.join('media/library/objects', str(instance.uniqueID))
    
    if os.path.exists(folder_path):
        shutil.rmtree(folder_path)
        print(f"Deleted folder: {folder_path}")