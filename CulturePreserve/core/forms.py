from django import forms
from .models import LibraryObject, LibraryObjectFile
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from .models import CustomUser

# Form for LibraryObject
class LibraryObjectForm(forms.ModelForm):
    class Meta:
        model = LibraryObject
        fields = ['title', 'description', 'category', 'era', 'region', 'style', 'thumbnail', 'author']

# Form for LibraryObjectFile
class LibraryObjectFileForm(forms.ModelForm):
    class Meta:
        model = LibraryObjectFile
        fields = ['file']

# Form for CustomUser creation
class CustomUserCreationForm(UserCreationForm):
    class Meta:
        model = CustomUser
        fields = ('username', 'email', 'age')

# Form for CustomUser change
class CustomUserChangeForm(UserChangeForm):
    class Meta:
        model = CustomUser
        fields = ('username', 'email', 'age')
