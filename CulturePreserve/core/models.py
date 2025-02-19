import random, os, shutil
from django.db import models
from django.urls import reverse
from django.db.models.signals import post_delete
from django.dispatch import receiver
from django.contrib.auth.models import BaseUserManager, AbstractBaseUser
from django.contrib.auth.models import PermissionsMixin
from django.core.validators import MaxValueValidator


def generate_unique_id():
    return random.randint(100000000000000, 999999999999999)

class CustomUserManager(BaseUserManager):
    def create_user(self, username, age, password=None, **extra_fields):
        if not username:
            raise ValueError("The Username must be set")
        if age is None:
            raise ValueError("The Age must be set")
        
        username = self.model.normalize_username(username)
        user = self.model(username=username, age=age, **extra_fields)
        user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_superuser(self, username, age, password=None, **extra_fields):
        if not password:
            raise ValueError("Superusers must have a password.")

        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)

        user = self.create_user(username=username, age=age, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user


class CustomUser(AbstractBaseUser, PermissionsMixin):
    username = models.CharField(max_length=255, unique=True)
    age = models.PositiveIntegerField(validators=[MaxValueValidator(150)])
    is_staff = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = ['age']

    objects = CustomUserManager()

    def __str__(self):
        return self.username

class LibraryCategory(models.Model):
    name = models.CharField(max_length=255)
    description = models.TextField()

    class Meta:
        verbose_name_plural = 'Library Categories'

    def __str__(self):
        return self.name


def library_content_upload(instance, filename):
    return f'library/objects/{instance.content.uniqueID}/content/{filename}'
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

    rejected_reason = models.TextField(null=True, blank=True)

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
            if os.path.exists(file.file.path):
                os.remove(file.file.path)
        super().delete(*args, **kwargs)

    def __str__(self):
        return str(self.uniqueID)

    def get_absolute_url(self):
        return reverse('core:detail', kwargs={'pk': self.pk}) 

class UploadedFile(models.Model):
    content = models.ForeignKey(LibraryObject, related_name="files", on_delete=models.CASCADE)
    file_name = models.CharField(max_length=255)
    file_type = models.CharField(max_length=50)
    processed_content = models.TextField(null=True, blank=True)
    language = models.CharField(max_length=50, default='en')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.file_name
    

class Summary(models.Model):
    content = models.ForeignKey(LibraryObject, related_name="summaries", on_delete=models.CASCADE)
    age = models.IntegerField()
    summary = models.TextField()
    significance = models.TextField()
    facts = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)    

    def __str__(self):
        return self.content.title
    

class Conversation(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    content = models.ForeignKey(LibraryObject, on_delete=models.CASCADE, default=None, null=True, related_name='conversations')

    def __str__(self):
        if self.content is None:
            return f"Conversation by {self.user.username}"
        return f"Conversation by {self.user.username} on {self.content.title}"
    
class Message(models.Model):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='messages')
    message = models.TextField()
    ai_response = models.TextField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    
@receiver(post_delete, sender=LibraryObject)
def delete_library_object_folder(sender, instance, **kwargs):    
    folder_path = os.path.join('media/library/objects', str(instance.uniqueID))
    
    if os.path.exists(folder_path):
        shutil.rmtree(folder_path)
        print(f"Deleted folder: {folder_path}")
        print('Current objects in the folder:', os.listdir('media/library/objects'))