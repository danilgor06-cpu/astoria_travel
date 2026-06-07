from django import forms
from django.core.validators import MaxValueValidator, MinValueValidator

from .models import Review


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ('rating', 'comment')
        labels = {
            'rating': 'Оценка (1–5)',
            'comment': 'Комментарий',
        }
        widgets = {
            'rating': forms.NumberInput(
                attrs={
                    'class': 'cb-input',
                    'min': 1,
                    'max': 5,
                }
            ),
            'comment': forms.Textarea(
                attrs={
                    'class': 'cb-input',
                    'rows': 4,
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['rating'].validators = [
            MinValueValidator(1),
            MaxValueValidator(5),
        ]
