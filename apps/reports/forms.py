from django import forms
from django.db import models
from apps.accounts.models import User
from apps.projects.models import Project
from apps.clients.models import Client


class ReportFilterForm(forms.Form):
    """Base form for report filtering with date ranges"""
    start_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        label='Start Date'
    )
    end_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        label='End Date'
    )


class TimeSummaryFilterForm(ReportFilterForm):
    """Filter form for time summary reports"""
    user = forms.ModelChoiceField(
        queryset=User.objects.filter(is_active=True),
        required=False,
        empty_label="All Users",
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='User'
    )
    project = forms.ModelChoiceField(
        queryset=Project.objects.active(),
        required=False,
        empty_label="All Projects",
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='Project'
    )
    client = forms.ModelChoiceField(
        queryset=Client.objects.filter(is_active=True),
        required=False,
        empty_label="All Clients",
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='Client'
    )
    status = forms.ChoiceField(
        choices=[('', 'All Status')],
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='Status'
    )

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

        # Import here to avoid circular import
        from apps.timetracker.models import TimeEntry

        # Update status choices with actual model choices
        self.fields['status'].choices = [('', 'All Status')] + list(TimeEntry.Status.choices)

        # Filter queryset based on user role
        if user:
            if user.is_freelancer:
                # Freelancers only see their own data
                self.fields['user'].queryset = User.objects.filter(pk=user.pk)
                self.fields['user'].initial = user
                self.fields['user'].widget.attrs['disabled'] = True
                self.fields['project'].queryset = Project.objects.filter(assigned_freelancers=user)
            elif user.is_team_lead:
                # Team leads see their team
                self.fields['user'].queryset = User.objects.filter(
                    models.Q(team_lead=user) | models.Q(pk=user.pk)
                )


class ProjectBudgetFilterForm(ReportFilterForm):
    """Filter form for project budget reports"""
    project = forms.ModelChoiceField(
        queryset=Project.objects.all(),
        required=False,
        empty_label="All Projects",
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='Project'
    )
    client = forms.ModelChoiceField(
        queryset=Client.objects.filter(is_active=True),
        required=False,
        empty_label="All Clients",
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='Client'
    )
    status = forms.ChoiceField(
        choices=[
            ('', 'All Status'),
            ('ACTIVE', 'Active'),
            ('ON_HOLD', 'On Hold'),
            ('COMPLETED', 'Completed'),
            ('CANCELLED', 'Cancelled'),
        ],
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='Project Status'
    )


class UserActivityFilterForm(ReportFilterForm):
    """Filter form for user activity reports"""
    user = forms.ModelChoiceField(
        queryset=User.objects.filter(is_active=True),
        required=False,
        empty_label="All Users",
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='User'
    )

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

        if user:
            if user.is_freelancer:
                # Freelancers only see their own data
                self.fields['user'].queryset = User.objects.filter(pk=user.pk)
                self.fields['user'].initial = user
                self.fields['user'].widget.attrs['disabled'] = True
            elif user.is_team_lead:
                # Team leads see their team
                self.fields['user'].queryset = User.objects.filter(
                    models.Q(team_lead=user) | models.Q(pk=user.pk)
                )


class BillingSummaryFilterForm(ReportFilterForm):
    """Filter form for billing summary reports"""

    project = forms.ModelChoiceField(
        queryset=Project.objects.all(),
        required=False,
        empty_label="All Projects",
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='Project'
    )
    client = forms.ModelChoiceField(
        queryset=Client.objects.filter(is_active=True),
        required=False,
        empty_label="All Clients",
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='Client'
    )
    status = forms.ChoiceField(
        choices=[
            ('', 'All Status'),
            ('ACTIVE', 'Active'),
            ('ON_HOLD', 'On Hold'),
            ('COMPLETED', 'Completed'),
            ('CANCELLED', 'Cancelled'),
        ],
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'}),
        label='Project Status'
    )
