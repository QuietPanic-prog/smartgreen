from django import forms
from django.utils import timezone

from .models import HydroponicUnit, Plant


class HydroponicUnitForm(forms.ModelForm):
    """Форма создания/редактирования объекта гидропоники"""

    class Meta:
        model = HydroponicUnit
        fields = ['name', 'description', 'location', 'unit_type', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Введите название установки',
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Описание установки',
            }),
            'location': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Расположение (напр. Теплица №1, Стеллаж A)',
            }),
            'unit_type': forms.Select(attrs={
                'class': 'form-select',
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input',
            }),
        }

    def clean_name(self):
        name = self.cleaned_data.get('name', '').strip()
        if not name:
            raise forms.ValidationError('Название не может быть пустым.')
        if len(name) > 200:
            raise forms.ValidationError('Название не может превышать 200 символов.')
        return name


class PlantForm(forms.ModelForm):
    """Форма создания/редактирования растения"""

    class Meta:
        model = Plant
        fields = ['name', 'variety', 'planted_date', 'growth_stage', 'health_status', 'notes']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Название растения',
            }),
            'variety': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Сорт растения',
            }),
            'planted_date': forms.DateInput(attrs={
                'class': 'form-control',
                'type': 'date',
            }, format='%Y-%m-%d'),
            'growth_stage': forms.Select(attrs={
                'class': 'form-select',
            }),
            'health_status': forms.Select(attrs={
                'class': 'form-select',
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Заметки по уходу за растением',
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Разрешаем HTML5-виджету корректно парсить дату
        self.fields['planted_date'].input_formats = ['%Y-%m-%d']

    def clean_planted_date(self):
        planted_date = self.cleaned_data.get('planted_date')
        if planted_date and planted_date > timezone.now().date():
            raise forms.ValidationError('Дата посадки не может быть в будущем.')
        return planted_date
