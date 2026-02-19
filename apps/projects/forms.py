from django import forms
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Fieldset, Submit, Row, Column
from .models import Project, ProjectAssignment
from apps.clients.models import Client
from apps.accounts.models import User


class ProjectForm(forms.ModelForm):
    """Form for creating and updating projects."""

    new_client_name = forms.CharField(
        required=False,
        label='New client name',
        widget=forms.TextInput(attrs={'placeholder': 'Add a new client name'}),
        help_text='Optional. If provided, a new client will be created and used.'
    )

    primary_freelancer = forms.ModelChoiceField(
        queryset=User.objects.filter(role__in=[User.Role.FREELANCER, User.Role.ADMIN]),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'}),
        help_text='Optional primary freelancer for this project.'
    )

    class Meta:
        model = Project
        fields = ['name', 'client', 'project_source', 'description', 'status', 'start_date', 'end_date',
                  'due_date', 'priority', 'budget_hours', 'budget_amount', 'hourly_rate', 'docs_folder',
                  'delivery_folder', 'assigned_freelancers', 'primary_freelancer']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'end_date': forms.DateInput(attrs={'type': 'date'}),
            'due_date': forms.DateInput(attrs={'type': 'date'}),
            'docs_folder': forms.TextInput(attrs={'placeholder': 'OneDrive folder link or path'}),
            'delivery_folder': forms.TextInput(attrs={'placeholder': 'OneDrive folder link or path'}),
            'assigned_freelancers': forms.CheckboxSelectMultiple(),
        }

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields['primary_freelancer'].initial = self.instance.primary_freelancer
        self.fields['client'].required = False
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.layout = Layout(
            Fieldset(
                'Project Information',
                Row(
                    Column('name', css_class='col-md-6'),
                    Column('client', css_class='col-md-6'),
                ),
                Row(
                    Column('new_client_name', css_class='col-md-6'),
                    Column('project_source', css_class='col-md-6'),
                ),
                'description',
                Row(
                    Column('status', css_class='col-md-6'),
                ),
            ),
            Fieldset(
                'Schedule',
                Row(
                    Column('start_date', css_class='col-md-6'),
                    Column('end_date', css_class='col-md-6'),
                ),
                Row(
                    Column('due_date', css_class='col-md-6'),
                    Column('priority', css_class='col-md-6'),
                ),
            ),
            Fieldset(
                'Budget',
                Row(
                    Column('budget_hours', css_class='col-md-6'),
                    Column('budget_amount', css_class='col-md-6'),
                ),
                Row(
                    Column('hourly_rate', css_class='col-md-6'),
                ),
            ),
            Fieldset(
                'Project Folders',
                Row(
                    Column('docs_folder', css_class='col-md-6'),
                    Column('delivery_folder', css_class='col-md-6'),
                ),
            ),
            Fieldset(
                'Team Assignment',
                'assigned_freelancers',
                'primary_freelancer',
            ),
            Submit('submit', 'Save Project', css_class='btn btn-primary')
        )

    def clean(self):
        cleaned_data = super().clean()
        primary = cleaned_data.get('primary_freelancer')
        assigned = cleaned_data.get('assigned_freelancers')
        client = cleaned_data.get('client')
        new_client_name = cleaned_data.get('new_client_name')

        if primary and assigned and primary not in assigned:
            self.add_error('primary_freelancer', 'Primary freelancer must be assigned to the project.')

        if not client and not new_client_name:
            self.add_error('client', 'Select an existing client or add a new client name.')

        return cleaned_data

    def save(self, commit=True):
        new_client_name = (self.cleaned_data.get('new_client_name') or '').strip()
        if new_client_name:
            client, _ = Client.objects.get_or_create(
                name=new_client_name,
                defaults={'created_by': self.user}
            )
            self.instance.client = client

        project = super().save(commit=commit)
        if commit:
            primary = self.cleaned_data.get('primary_freelancer')
            if project.pk:
                ProjectAssignment.objects.filter(project=project).update(is_primary=False)
                if primary:
                    ProjectAssignment.objects.update_or_create(
                        project=project,
                        freelancer=primary,
                        defaults={'is_primary': True}
                    )

        return project
