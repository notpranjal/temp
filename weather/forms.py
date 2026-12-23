from django import forms


class CityForm(forms.Form):
    city = forms.CharField(
        label='City',
        max_length=80,
        widget=forms.TextInput(attrs={
            'placeholder': 'Enter city name',
            'class': 'input-text'
        })
    )
    def clean_city(self):
        return ' '.join(self.cleaned_data['city'].split())

    mock = forms.BooleanField(
        label='Use mock data',
        required=False,
    )

