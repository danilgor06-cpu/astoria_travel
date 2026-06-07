from django import forms

from .models import Booking


class CreateBookingForm(forms.Form):
    full_name = forms.CharField(
        label='ФИО',
        max_length=255,
        widget=forms.TextInput(
            attrs={
                'class': 'cb-input',
            }
        ),
    )
    phone = forms.CharField(
        label='Телефон',
        max_length=20,
        widget=forms.TextInput(
            attrs={
                'class': 'cb-input',
                'autocomplete': 'tel',
            }
        ),
    )
    email = forms.EmailField(
        label='Email',
        widget=forms.EmailInput(
            attrs={
                'class': 'cb-input',
                'autocomplete': 'email',
            }
        ),
    )
    comment = forms.CharField(
        label='Комментарий',
        required=False,
        widget=forms.Textarea(
            attrs={
                'class': 'cb-input',
                'rows': 3,
            }
        ),
    )
    check_in_date = forms.DateField(widget=forms.HiddenInput())
    check_out_date = forms.DateField(widget=forms.HiddenInput())
    payment_method = forms.ChoiceField(
        label='Оплата',
        choices=Booking.PaymentMethod.choices,
        initial=Booking.PaymentMethod.ON_ARRIVAL,
        widget=forms.RadioSelect(
            attrs={'class': 'cb-payment-method-radio'},
        ),
    )
