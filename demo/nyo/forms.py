from django import forms
from .models import Solution, Comment, UserProfile
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User


class CustomUserCreationForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']


class UserProfileForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ['bio', 'avatar']


class SolutionForm(forms.ModelForm):
    class Meta:
        model = Solution
        fields = ['code', 'file']
        widgets = {
            'code': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Введите ваш код здесь...',
                'rows': 10
            }),
        }


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ['text', 'file']
        widgets = {
            'text': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Введите ваш комментарий...',
                'rows': 3
            }),
        }