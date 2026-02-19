from django import forms
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Layout, Fieldset, Submit, Row, Column
from .models import TimeEntry, Comment
from apps.projects.models import Project


class TimeEntryForm(forms.ModelForm):
    """Form for creating and updating time entries."""

    class Meta:
        model = TimeEntry
        fields = ['project', 'date', 'start_time', 'end_time', 'hours', 'description']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'start_time': forms.TimeInput(attrs={'type': 'time', 'class': 'form-control', 'step': '300'}),
            'end_time': forms.TimeInput(attrs={'type': 'time', 'class': 'form-control', 'step': '300'}),
            'hours': forms.NumberInput(attrs={'step': '0.25', 'class': 'form-control', 'readonly': 'readonly'}),
            'description': forms.Textarea(attrs={'rows': 4, 'class': 'form-control'}),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)

        # Filter projects to only show those assigned to the user
        if user:
            if user.is_admin:
                self.fields['project'].queryset = Project.objects.active()
            else:
                self.fields['project'].queryset = user.assigned_projects.filter(status='ACTIVE')

        # Make hours field not required since it can be calculated from times
        self.fields['hours'].required = False
        self.fields['hours'].help_text = 'Auto-calculated from start/end time, or enter manually'

        self.helper = FormHelper()
        self.helper.form_method = 'post'

        can_submit_for_approval = False
        if user:
            if not self.instance.pk:
                can_submit_for_approval = True
            elif self.instance.user_id == user.id and self.instance.status == 'DRAFT':
                can_submit_for_approval = True

        buttons = [Submit('submit', 'Save Time Entry', css_class='btn btn-primary')]
        if can_submit_for_approval:
            buttons.append(
                Submit(
                    'submit_for_approval',
                    'Save & Submit for Approval',
                    css_class='btn btn-success ms-2'
                )
            )

        self.helper.layout = Layout(
            Fieldset(
                'Time Entry Details',
                'project',
                'date',
                Row(
                    Column('start_time', css_class='col-md-4'),
                    Column('end_time', css_class='col-md-4'),
                    Column('hours', css_class='col-md-4'),
                ),
                'description',
            ),
            *buttons
        )

    def clean(self):
        """Validate that either time range or hours is provided."""
        cleaned_data = super().clean()
        start_time = cleaned_data.get('start_time')
        end_time = cleaned_data.get('end_time')
        hours = cleaned_data.get('hours')

        # Check if we have either time range or hours
        if not hours and not (start_time and end_time):
            raise forms.ValidationError(
                'Please provide either start/end time OR enter hours manually.'
            )

        # Validate that both start and end time are provided if one is
        if (start_time and not end_time) or (end_time and not start_time):
            raise forms.ValidationError(
                'Please provide both start time and end time.'
            )

        return cleaned_data


class CommentForm(forms.ModelForm):
    """Form for adding comments to time entries or projects."""

    class Meta:
        model = Comment
        fields = ['content']
        widgets = {
            'content': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Add your comment...'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_method = 'post'
        self.helper.form_tag = False
        self.helper.layout = Layout(
            'content',
            Submit('submit', 'Add Comment', css_class='btn btn-sm btn-primary')
        )
