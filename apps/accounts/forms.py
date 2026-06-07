from django import forms
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm, UserCreationForm
from django.core.exceptions import ValidationError

from .models import CustomUser

INPUT_CLASSES = 'cb-input'


class CustomUserCreationForm(UserCreationForm):
    email = forms.EmailField(required=True, widget=forms.EmailInput(attrs={'class': INPUT_CLASSES}))
    phone = forms.CharField(
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={'class': INPUT_CLASSES, 'autocomplete': 'tel'}),
    )

    class Meta:
        model = CustomUser
        fields = ('username', 'email', 'phone', 'password1', 'password2')
        widgets = {
            'username': forms.TextInput(attrs={'class': INPUT_CLASSES, 'autocomplete': 'username'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name in ('password1', 'password2'):
            self.fields[field_name].widget.attrs.update({'class': INPUT_CLASSES})

    def clean_phone(self):
        phone = self.cleaned_data.get('phone')
        if phone:
            if CustomUser.objects.filter(phone=phone).exists():
                raise ValidationError('This phone number is already in use.')
        return phone


class RegistrationForm(CustomUserCreationForm):
    role = forms.ChoiceField(
        label='Роль',
        choices=[('client', 'Клиент'), ('owner', 'Владелец')],
        initial='client',
        widget=forms.RadioSelect,
    )

    def save(self, commit=True):
        user = super().save(commit=False)
        user.is_owner = self.cleaned_data.get('role') == 'owner'
        if commit:
            user.save()
        return user


class LoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs.update(
            {'class': INPUT_CLASSES, 'autocomplete': 'username'}
        )
        self.fields['password'].widget.attrs.update(
            {'class': INPUT_CLASSES, 'autocomplete': 'current-password'}
        )


class UserProfileForm(forms.ModelForm):
    class Meta:
        model = CustomUser
        fields = ('first_name', 'last_name', 'email', 'phone', 'avatar')
        widgets = {
            'first_name': forms.TextInput(attrs={'class': INPUT_CLASSES}),
            'last_name': forms.TextInput(attrs={'class': INPUT_CLASSES}),
            'email': forms.EmailInput(attrs={'class': INPUT_CLASSES}),
            'phone': forms.TextInput(attrs={'class': INPUT_CLASSES, 'autocomplete': 'tel'}),
            'avatar': forms.FileInput(attrs={'class': 'cb-file-input'}),
        }

    def clean_phone(self):
        phone = self.cleaned_data.get('phone')
        if phone:
            qs = CustomUser.objects.filter(phone=phone)
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise ValidationError('This phone number is already in use.')
        return phone


class UserPasswordChangeForm(PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({'class': INPUT_CLASSES})
