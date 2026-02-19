from django import forms
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Fieldset, Submit, Row, Column
from .models import Client


class ClientForm(forms.ModelForm):
    """Form for creating and updating clients."""

    class Meta:
        model = Client
        fields = ['name', 'company', 'email', 'phone', 'address', 'is_active']
        widgets = {
            'address': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.layout = Layout(
            Fieldset(
                'Client Information',
                Row(
                    Column('name', css_class='col-md-6'),
                    Column('company', css_class='col-md-6'),
                ),
                Row(
                    Column('email', css_class='col-md-6'),
                    Column('phone', css_class='col-md-6'),
                ),
                'address',
                'is_active',
            ),
            Submit('submit', 'Save Client', css_class='btn btn-primary')
        )
