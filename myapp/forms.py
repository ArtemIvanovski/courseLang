from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError

from .models import Course, Theory, Practise, ProficiencyLevel
from .models import User, Language


class AdminCourseForm(forms.ModelForm):
    proficiency_level = forms.ChoiceField(
        choices=ProficiencyLevel.choices,
        widget=forms.Select(attrs={'class': 'form-control'})
    )

    class Meta:
        model = Course
        fields = ['name', 'description', 'language', 'proficiency_level']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'language': forms.Select(attrs={'class': 'form-control'}),
        }


class ProfileUpdateForm(forms.Form):
    field = forms.ChoiceField(
        choices=[
            ('login', 'Логин'),
            ('name', 'Имя'),
            ('email', 'Электронная почта')
        ],
        required=True,
        label='Выберите поле для изменения'
    )
    new_value = forms.CharField(max_length=150, required=True, label='Новое значение')

    def clean(self):
        cleaned_data = super().clean()
        field = cleaned_data.get('field')
        new_value = cleaned_data.get('new_value')

        if field == 'login':
            if User.objects.filter(username=new_value).exists():
                raise forms.ValidationError({'new_value': 'Этот логин уже занят.'})
        elif field == 'email':
            if User.objects.filter(email=new_value).exists():
                raise forms.ValidationError({'new_value': 'Этот email уже зарегистрирован.'})
        return cleaned_data


class LanguageForm(forms.ModelForm):
    class Meta:
        model = Language
        fields = ['name', 'difficulty', 'description']
        labels = {
            'name': 'Название языка',
            'difficulty': 'Сложность',
            'description': 'Описание',
        }
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Описание (не обязательно)'}),
        }


class UserRegistrationForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput())
    confirm_password = forms.CharField(widget=forms.PasswordInput())

    class Meta:
        model = User
        fields = ['login', 'name', 'email', 'password']

    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email=email).exists():
            raise ValidationError("Этот email уже зарегистрирован. Пожалуйста, используйте другой.")
        return email

    def clean_password(self):
        password = self.cleaned_data.get('password')
        if len(password) < 8:
            raise ValidationError("Пароль должен содержать не менее 8 символов.")
        if not any(char.isdigit() for char in password) or not any(char.isalpha() for char in password):
            raise ValidationError("Пароль должен содержать хотя бы одну букву и одну цифру.")
        return password

    def clean_login(self):
        login = self.cleaned_data.get('login')
        if User.objects.filter(login=login).exists():
            raise ValidationError("Этот логин уже занят. Пожалуйста, выберите другой.")
        return login

    def clean_confirm_password(self):
        password = self.cleaned_data.get('password')
        confirm_password = self.cleaned_data.get('confirm_password')
        if password != confirm_password:
            raise ValidationError("Пароли не совпадают.")
        return confirm_password


class UserLoginForm(AuthenticationForm):
    username = forms.CharField(label="Логин", max_length=255)
    password = forms.CharField(label="Пароль", widget=forms.PasswordInput)
