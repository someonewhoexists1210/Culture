from django import forms
from .models import LibraryObject
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from .models import CustomUser

class LibraryObjectForm(forms.ModelForm):
    class Meta:
        model = LibraryObject
        fields = ['title', 'description', 'category', 'era', 'region', 'style', 'thumbnail', 'author']


class CustomUserCreationForm(UserCreationForm):
    class Meta:
        model = CustomUser
        fields = ('username', 'email', 'age')

class CustomUserChangeForm(UserChangeForm):
    class Meta:
        model = CustomUser
        fields = ('username', 'email', 'age')
