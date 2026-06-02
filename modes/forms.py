from django import forms

from .models import OperationMode, ModeEvaluation


class OperationModeForm(forms.ModelForm):
    """Форма для создания/редактирования режима работы."""

    class Meta:
        model = OperationMode
        fields = [
            'name', 'description',
            'target_temp_min', 'target_temp_max',
            'target_humidity_min', 'target_humidity_max',
            'target_ph_min', 'target_ph_max',
            'watering_interval', 'light_hours',
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'target_temp_min': forms.NumberInput(attrs={
                'class': 'form-control', 'step': '0.1', 'min': '0', 'max': '50',
            }),
            'target_temp_max': forms.NumberInput(attrs={
                'class': 'form-control', 'step': '0.1', 'min': '0', 'max': '50',
            }),
            'target_humidity_min': forms.NumberInput(attrs={
                'class': 'form-control', 'step': '0.1', 'min': '0', 'max': '100',
            }),
            'target_humidity_max': forms.NumberInput(attrs={
                'class': 'form-control', 'step': '0.1', 'min': '0', 'max': '100',
            }),
            'target_ph_min': forms.NumberInput(attrs={
                'class': 'form-control', 'step': '0.1', 'min': '0', 'max': '14',
            }),
            'target_ph_max': forms.NumberInput(attrs={
                'class': 'form-control', 'step': '0.1', 'min': '0', 'max': '14',
            }),
            'watering_interval': forms.NumberInput(attrs={
                'class': 'form-control', 'min': '1', 'max': '1440',
            }),
            'light_hours': forms.NumberInput(attrs={
                'class': 'form-control', 'min': '0', 'max': '24',
            }),
        }

    def clean(self):
        cleaned_data = super().clean()
        temp_min = cleaned_data.get('target_temp_min')
        temp_max = cleaned_data.get('target_temp_max')
        humidity_min = cleaned_data.get('target_humidity_min')
        humidity_max = cleaned_data.get('target_humidity_max')
        ph_min = cleaned_data.get('target_ph_min')
        ph_max = cleaned_data.get('target_ph_max')

        if temp_min is not None and temp_max is not None and temp_min >= temp_max:
            raise forms.ValidationError('Мин. температура должна быть меньше макс.')

        if humidity_min is not None and humidity_max is not None and humidity_min >= humidity_max:
            raise forms.ValidationError('Мин. влажность должна быть меньше макс.')

        if ph_min is not None and ph_max is not None and ph_min >= ph_max:
            raise forms.ValidationError('Мин. pH должен быть меньше макс.')

        return cleaned_data


class ModeAssignmentForm(forms.Form):
    """Форма назначения режима на установку (unit задаётся во view)."""
    mode = forms.ModelChoiceField(
        queryset=OperationMode.objects.all(),
        label='Режим работы',
        widget=forms.Select(attrs={'class': 'form-control'}),
    )


class ModeEvaluationForm(forms.ModelForm):
    """Форма оценки эффективности режима."""

    class Meta:
        model = ModeEvaluation
        fields = ['plant', 'rating', 'plant_health', 'comment']
        widgets = {
            'plant': forms.Select(attrs={'class': 'form-control'}),
            'rating': forms.NumberInput(attrs={
                'class': 'form-control', 'min': '1', 'max': '10', 'step': '1',
            }),
            'plant_health': forms.Select(attrs={'class': 'form-control'}),
            'comment': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }
