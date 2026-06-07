from django import forms

from apps.camps.models import Camp

OWNER_INPUT = 'cb-input'


class OwnerCampForm(forms.ModelForm):
    class Meta:
        model = Camp
        fields = (
            'name',
            'description',
            'camp_type',
            'price_per_night',
            'address',
            'latitude',
            'longitude',
        )
        widgets = {
            'name': forms.TextInput(attrs={'class': OWNER_INPUT}),
            'description': forms.Textarea(attrs={'class': OWNER_INPUT, 'rows': 5}),
            'camp_type': forms.Select(attrs={'class': OWNER_INPUT}),
            'price_per_night': forms.NumberInput(
                attrs={'class': OWNER_INPUT, 'step': '0.01', 'min': '0'}
            ),
            'address': forms.TextInput(attrs={'class': OWNER_INPUT}),
            'latitude': forms.HiddenInput(attrs={'id': 'id_latitude'}),
            'longitude': forms.HiddenInput(attrs={'id': 'id_longitude'}),
        }
