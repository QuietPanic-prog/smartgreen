import re

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Submit, Row, Column, Field, Div, HTML

from .models import CustomUser


class LoginForm(AuthenticationForm):
    """Форма входа в систему."""

    username = forms.CharField(
        label='Имя пользователя',
        max_length=150,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Введите имя пользователя',
            'required': True,
            'autofocus': True,
        }),
    )
    password = forms.CharField(
        label='Пароль',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Введите пароль',
            'required': True,
            'minlength': '8',
        }),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.layout = Layout(
            Field('username', css_class='mb-3'),
            Field('password', css_class='mb-3'),
            Div(
                Submit('submit', 'Войти', css_class='btn btn-primary w-100'),
                css_class='d-grid gap-2',
            ),
        )


class RegisterForm(UserCreationForm):
    """Форма регистрации нового пользователя."""

    username = forms.CharField(
        label='Имя пользователя',
        max_length=150,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Имя пользователя',
            'required': True,
            'minlength': '3',
            'pattern': r'^[\w.@+-]+$',
            'title': 'Только буквы, цифры и символы @/./+/-/_',
        }),
    )
    email = forms.EmailField(
        label='Email',
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'email@example.com',
            'required': True,
        }),
    )
    first_name = forms.CharField(
        label='Имя',
        max_length=150,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Имя',
            'required': True,
            'minlength': '2',
        }),
    )
    last_name = forms.CharField(
        label='Фамилия',
        max_length=150,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Фамилия',
            'required': True,
            'minlength': '2',
        }),
    )
    patronymic = forms.CharField(
        label='Отчество',
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Отчество (необязательно)',
        }),
    )
    phone = forms.CharField(
        label='Телефон',
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '+7 (999) 123-45-67',
            'pattern': r'^[\d\s\+\-\(\)]+$',
            'title': 'Введите корректный номер телефона',
        }),
    )
    password1 = forms.CharField(
        label='Пароль',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Пароль',
            'required': True,
            'minlength': '8',
        }),
    )
    password2 = forms.CharField(
        label='Подтверждение пароля',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Повторите пароль',
            'required': True,
            'minlength': '8',
        }),
    )

    class Meta:
        model = CustomUser
        fields = [
            'username', 'email', 'first_name', 'last_name',
            'patronymic', 'phone', 'password1', 'password2',
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.layout = Layout(
            Field('username', css_class='mb-3'),
            Field('email', css_class='mb-3'),
            Row(
                Column(Field('first_name'), css_class='col-md-4 mb-3'),
                Column(Field('last_name'), css_class='col-md-4 mb-3'),
                Column(Field('patronymic'), css_class='col-md-4 mb-3'),
            ),
            Field('phone', css_class='mb-3'),
            Row(
                Column(Field('password1'), css_class='col-md-6 mb-3'),
                Column(Field('password2'), css_class='col-md-6 mb-3'),
            ),
            Div(
                Submit('submit', 'Зарегистрироваться', css_class='btn btn-success w-100'),
                css_class='d-grid gap-2',
            ),
        )

    def clean_email(self):
        """Проверяет уникальность email."""
        email = self.cleaned_data.get('email')
        if email and CustomUser.objects.filter(email=email).exists():
            raise forms.ValidationError('Пользователь с таким email уже зарегистрирован.')
        return email

    def clean_phone(self):
        """Валидация номера телефона."""
        phone = self.cleaned_data.get('phone', '')
        if phone:
            cleaned = re.sub(r'[\s\-\(\)]', '', phone)
            if not re.match(r'^\+?\d{10,15}$', cleaned):
                raise forms.ValidationError('Введите корректный номер телефона.')
        return phone

    def clean_first_name(self):
        """Проверяет, что имя содержит только буквы."""
        first_name = self.cleaned_data.get('first_name', '')
        if first_name and not re.match(r'^[а-яА-ЯёЁa-zA-Z\s\-]+$', first_name):
            raise forms.ValidationError('Имя может содержать только буквы, пробелы и дефисы.')
        return first_name

    def clean_last_name(self):
        """Проверяет, что фамилия содержит только буквы."""
        last_name = self.cleaned_data.get('last_name', '')
        if last_name and not re.match(r'^[а-яА-ЯёЁa-zA-Z\s\-]+$', last_name):
            raise forms.ValidationError('Фамилия может содержать только буквы, пробелы и дефисы.')
        return last_name


class ProfileForm(forms.ModelForm):
    """Форма редактирования профиля пользователя."""

    first_name = forms.CharField(
        label='Имя',
        max_length=150,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'required': True,
            'minlength': '2',
        }),
    )
    last_name = forms.CharField(
        label='Фамилия',
        max_length=150,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'required': True,
            'minlength': '2',
        }),
    )
    patronymic = forms.CharField(
        label='Отчество',
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
        }),
    )
    email = forms.EmailField(
        label='Email',
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'required': True,
        }),
    )
    phone = forms.CharField(
        label='Телефон',
        max_length=20,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': '+7 (999) 123-45-67',
            'pattern': r'^[\d\s\+\-\(\)]+$',
            'title': 'Введите корректный номер телефона',
        }),
    )
    email_notifications = forms.BooleanField(
        label='Получать Email-уведомления',
        required=False,
        widget=forms.CheckboxInput(attrs={
            'class': 'form-check-input',
        }),
    )

    class Meta:
        model = CustomUser
        fields = ['first_name', 'last_name', 'patronymic', 'email', 'phone', 'email_notifications']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.layout = Layout(
            Row(
                Column(Field('first_name'), css_class='col-md-4 mb-3'),
                Column(Field('last_name'), css_class='col-md-4 mb-3'),
                Column(Field('patronymic'), css_class='col-md-4 mb-3'),
            ),
            Field('email', css_class='mb-3'),
            Field('phone', css_class='mb-3'),
            Div(
                Field('email_notifications'),
                css_class='form-check mb-3',
            ),
            Div(
                Submit('submit', 'Сохранить', css_class='btn btn-primary'),
                HTML('&nbsp;'),
                HTML('<a href="{% url \'accounts:profile\' %}" class="btn btn-secondary">Отмена</a>'),
                css_class='mt-3',
            ),
        )

    def clean_email(self):
        """Проверяет уникальность email (исключая текущего пользователя)."""
        email = self.cleaned_data.get('email')
        if email:
            qs = CustomUser.objects.filter(email=email).exclude(pk=self.instance.pk)
            if qs.exists():
                raise forms.ValidationError('Пользователь с таким email уже зарегистрирован.')
        return email

    def clean_phone(self):
        """Валидация номера телефона."""
        phone = self.cleaned_data.get('phone', '')
        if phone:
            cleaned = re.sub(r'[\s\-\(\)]', '', phone)
            if not re.match(r'^\+?\d{10,15}$', cleaned):
                raise forms.ValidationError('Введите корректный номер телефона.')
        return phone

    def clean_first_name(self):
        """Проверяет, что имя содержит только буквы."""
        first_name = self.cleaned_data.get('first_name', '')
        if first_name and not re.match(r'^[а-яА-ЯёЁa-zA-Z\s\-]+$', first_name):
            raise forms.ValidationError('Имя может содержать только буквы, пробелы и дефисы.')
        return first_name

    def clean_last_name(self):
        """Проверяет, что фамилия содержит только буквы."""
        last_name = self.cleaned_data.get('last_name', '')
        if last_name and not re.match(r'^[а-яА-ЯёЁa-zA-Z\s\-]+$', last_name):
            raise forms.ValidationError('Фамилия может содержать только буквы, пробелы и дефисы.')
        return last_name
