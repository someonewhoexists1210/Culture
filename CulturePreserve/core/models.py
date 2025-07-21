import random
from django.db import models
from django.urls import reverse
from django.contrib.auth.models import BaseUserManager, AbstractBaseUser
from django.contrib.auth.models import PermissionsMixin
from django.core.validators import MaxValueValidator


def generate_unique_id():
    test = random.randint(1000000000, 2**31 - 1)
    while LibraryObject.objects.filter(uniqueID=test).exists():
        test = random.randint(1000000000, 2**31 - 1)
    return test

class CustomUserManager(BaseUserManager):
    def create_user(self, username, age=None, password=None, **extra_fields):
        if not username:
            raise ValueError("The Username must be set")
        
        username = self.model.normalize_username(username)
        if age is None:
            age = self.model._meta.get_field('age').get_default()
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
    age = models.PositiveIntegerField(validators=[MaxValueValidator(150)], default=30, blank=True)
    profile_picture = models.ImageField(upload_to='profile_pictures/', null=True, blank=True)
    is_staff = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    USERNAME_FIELD = 'username'
    REQUIRED_FIELDS = ['age']

    objects = CustomUserManager()

    def __str__(self):
        return self.username

def library_content_upload(instance, filename):
    return f'library/objects/{instance.content.uniqueID}/content/{filename}'
def library_thumbnail_upload(instance, filename):
    return f'library/objects/{instance.uniqueID}/thumbnail/{filename}'

class LibraryObject(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
        ('ERRORED', 'Error'),
    ]
    
    uniqueID = models.IntegerField(default=generate_unique_id, unique=True, primary_key=True)
    title = models.CharField(max_length=255)
    description = models.TextField()

    category = models.CharField(max_length=255)
    region = models.CharField(max_length=255)

    thumbnail = models.ImageField(upload_to=library_thumbnail_upload)
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE)

    rejected_reason = models.TextField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    views = models.IntegerField(default=0)
    viewers = models.ManyToManyField(CustomUser, related_name='viewed_objects', blank=True)
    liked = models.ManyToManyField(CustomUser, related_name='liked_objects', blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')

    class Meta:
        verbose_name_plural = 'Library Objects'
        
    @property
    def liked_count(self):
        return self.liked.count()

    def __str__(self):
        return str(self.uniqueID)

    def get_absolute_url(self):
        return reverse('api-library-detail', kwargs={'id': self.uniqueID}) 
   
class Summary(models.Model):
    content = models.ForeignKey(LibraryObject, related_name="summaries", on_delete=models.CASCADE)
    age = models.IntegerField()
    summary = models.TextField()

    class Meta:
        verbose_name_plural = 'Summaries'

    def __str__(self):
        return f"{self.content.title} - Age {self.age}"
    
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
    timestamp = models.DateTimeField(auto_now_add=True)

class AIResponse(models.Model):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='ai_responses')
    response = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)

class Discussion(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    title = models.CharField(max_length=255)
    upvotes = models.ManyToManyField(CustomUser, related_name='upvoted_discussions', blank=True)
    downvotes = models.ManyToManyField(CustomUser, related_name='downvoted_discussions', blank=True)
    text = models.TextField()
    category = models.TextField()
    date_created = models.DateTimeField(auto_now_add=True)
    
    @property
    def upvote_count(self):
        return self.upvotes.count()
    
    @property
    def downvote_count(self):
        return self.downvotes.count()
    
    @property
    def total_comments(self):
        return self.comments.count()

    def __str__(self):
        return f"Discussion by {self.user.username} on {self.title}"

class Comment(models.Model):
    discussion = models.ForeignKey(Discussion, related_name='comments', on_delete=models.CASCADE)
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    text = models.TextField()
    # parent = models.ForeignKey('self', null=True, blank=True, related_name='replies', on_delete=models.CASCADE)
    date_created = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Comment by {self.user.username} on {self.discussion.title}"
    
class Metadata(models.Model):
    content = models.ForeignKey(LibraryObject, related_name="metadata", on_delete=models.CASCADE)
    timeToExplore = models.IntegerField(default=0)
    type = models.CharField(max_length=50, default='Cultural')
    origin = models.CharField(max_length=50, default='India')
    period = models.CharField(max_length=50, default='Medieval')
    practitioners = models.CharField(max_length=255, default='Local Artisans')
    occasions = models.CharField(max_length=255, default='Festivals')
    significance = models.TextField(default='Cultural Significance')

    def __str__(self):
        return f"Metadata for {self.content.title}"