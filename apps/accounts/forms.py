"""
Forms for user management
"""
from django import forms
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from .models import User


class UserCreateForm(UserCreationForm):
    """Form for creating new users (admin only)"""

    class Meta:
        model = User
        fields = [
            'username', 'email', 'first_name', 'last_name',
            'role', 'hourly_rate', 'team_lead', 'is_active'
        ]
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'role': forms.Select(attrs={'class': 'form-select'}),
            'hourly_rate': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'team_lead': forms.Select(attrs={'class': 'form-select'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
        help_texts = {
            'username': 'Required. 150 characters or fewer. Letters, digits and @/./+/-/_ only.',
            'email': 'Optional. Will be used for notifications.',
            'role': 'User role determines access permissions.',
            'hourly_rate': 'Default billing rate in USD per hour.',
            'team_lead': 'Assign a team lead (for freelancers only).',
        }

    password1 = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        help_text='Password must be at least 8 characters.'
    )
    password2 = forms.CharField(
        label='Confirm Password',
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        help_text='Enter the same password again for verification.'
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Filter team_lead choices to only show Team Leads
        self.fields['team_lead'].queryset = User.objects.filter(
            role__in=[User.Role.TEAM_LEAD, User.Role.ADMIN]
        )
        self.fields['team_lead'].required = False

        # Make email required
        self.fields['email'].required = True

    def clean(self):
        cleaned_data = super().clean()
        role = cleaned_data.get('role')
        team_lead = cleaned_data.get('team_lead')

        # Validate team_lead assignment
        if role == User.Role.FREELANCER and not team_lead:
            self.add_error('team_lead', 'Freelancers must be assigned to a team lead.')
        elif role != User.Role.FREELANCER and team_lead:
            cleaned_data['team_lead'] = None  # Clear team_lead for non-freelancers

        return cleaned_data


class UserUpdateForm(forms.ModelForm):
    """Form for updating existing users (admin only)"""

    new_password1 = forms.CharField(
        label='New Password',
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        required=False,
        help_text='Leave blank to keep the current password.'
    )
    new_password2 = forms.CharField(
        label='Confirm New Password',
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        required=False,
        help_text='Enter the same password again for verification.'
    )

    class Meta:
        model = User
        fields = [
            'username', 'email', 'first_name', 'last_name',
            'role', 'hourly_rate', 'team_lead', 'is_active'
        ]
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'role': forms.Select(attrs={'class': 'form-select'}),
            'hourly_rate': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0'}),
            'team_lead': forms.Select(attrs={'class': 'form-select'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Filter team_lead choices to only show Team Leads
        team_lead_queryset = User.objects.filter(
            role__in=[User.Role.TEAM_LEAD, User.Role.ADMIN]
        )
        if self.instance and self.instance.team_lead_id:
            team_lead_queryset = team_lead_queryset | User.objects.filter(pk=self.instance.team_lead_id)
        self.fields['team_lead'].queryset = team_lead_queryset
        self.fields['team_lead'].required = False

        # Make email required
        self.fields['email'].required = True

    def clean(self):
        cleaned_data = super().clean()
        role = cleaned_data.get('role')
        team_lead = cleaned_data.get('team_lead')
        new_password1 = cleaned_data.get('new_password1')
        new_password2 = cleaned_data.get('new_password2')

        # Validate team_lead assignment
        if role == User.Role.FREELANCER and not team_lead:
            self.add_error('team_lead', 'Freelancers must be assigned to a team lead.')
        elif role != User.Role.FREELANCER and team_lead:
            cleaned_data['team_lead'] = None  # Clear team_lead for non-freelancers

        if new_password1 or new_password2:
            if new_password1 != new_password2:
                self.add_error('new_password2', 'Passwords do not match.')
            elif len(new_password1) < 8:
                self.add_error('new_password1', 'Password must be at least 8 characters long.')

        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        new_password = self.cleaned_data.get('new_password1')
        if new_password:
            user.set_password(new_password)
        if commit:
            user.save()
            self.save_m2m()
        return user


class PasswordResetForm(forms.Form):
    """Form for resetting user password (admin only)"""

    new_password1 = forms.CharField(
        label='New Password',
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        help_text='Password must be at least 8 characters.'
    )
    new_password2 = forms.CharField(
        label='Confirm New Password',
        widget=forms.PasswordInput(attrs={'class': 'form-control'}),
        help_text='Enter the same password again for verification.'
    )

    def clean(self):
        cleaned_data = super().clean()
        password1 = cleaned_data.get('new_password1')
        password2 = cleaned_data.get('new_password2')

        if password1 and password2 and password1 != password2:
            raise forms.ValidationError('Passwords do not match.')

        if password1 and len(password1) < 8:
            raise forms.ValidationError('Password must be at least 8 characters long.')

        return cleaned_data


class ProfileUpdateForm(forms.ModelForm):
    """Form for users to update their own profile"""

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email']
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['email'].required = True
