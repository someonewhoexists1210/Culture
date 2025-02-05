from django import forms
from .models import LibraryObject
from .models import CustomUser

class LibraryObjectForm(forms.ModelForm):
    class Meta:
        model = LibraryObject
        fields = ['title', 'description', 'category', 'era', 'region', 'style', 'thumbnail', 'author']


class CustomUserCreationForm(forms.ModelForm):
    class Meta:
        model = CustomUser
        fields = ['username', 'age'] 
        widgets = {
            'username': forms.TextInput(attrs={'id': 'username' ,'required': True}),
            'age': forms.NumberInput(attrs={'min': 0, 'max': 150, 'required': True, 'id': 'age'}),
        }

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_unusable_password()
        if commit:
            user.save()
        return user