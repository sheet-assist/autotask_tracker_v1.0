from django.shortcuts import render
from django.views.generic import TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Sum, Count, Q, F
from django.http import HttpResponse
from datetime import datetime, timedelta

from apps.timetracker.models import TimeEntry
from apps.projects.models import Project
from apps.clients.models import Client
from apps.accounts.models import User
from apps.accounts.mixins import TeamLeadRequiredMixin
from .forms import (
    TimeSummaryFilterForm,
    ProjectBudgetFilterForm,
    UserActivityFilterForm,
    BillingSummaryFilterForm,
)
from .utils import export_time_entries_to_excel, export_project_summary_to_excel, export_user_activity_to_excel


class TimeSummaryReportView(TeamLeadRequiredMixin, TemplateView):
    """Time summary report with filtering"""
    template_name = 'reports/time_summary.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        form = TimeSummaryFilterForm(self.request.GET, user=self.request.user)
        context['form'] = form

        # Base queryset based on user role
        queryset = TimeEntry.objects.filter(is_active=True)
        if self.request.user.is_freelancer:
            queryset = queryset.filter(user=self.request.user)
        elif self.request.user.is_team_lead:
            queryset = queryset.filter(
                Q(user=self.request.user) | Q(user__team_lead=self.request.user)
            )

        # Apply filters
        if form.is_valid():
            if form.cleaned_data.get('start_date'):
                queryset = queryset.filter(date__gte=form.cleaned_data['start_date'])
            if form.cleaned_data.get('end_date'):
                queryset = queryset.filter(date__lte=form.cleaned_data['end_date'])
            if form.cleaned_data.get('user'):
                queryset = queryset.filter(user=form.cleaned_data['user'])
            if form.cleaned_data.get('project'):
                queryset = queryset.filter(project=form.cleaned_data['project'])
            if form.cleaned_data.get('client'):
                queryset = queryset.filter(project__client=form.cleaned_data['client'])
            if form.cleaned_data.get('status'):
                queryset = queryset.filter(status=form.cleaned_data['status'])

        # Calculate totals
        aggregates = queryset.aggregate(
            total_hours=Sum('hours'),
            total_amount=Sum('billable_amount'),
            total_entries=Count('id')
        )

        context['entries'] = queryset.order_by('-date')[:100]  # Limit to 100 most recent
        context['total_hours'] = aggregates['total_hours'] or 0
        context['total_amount'] = aggregates['total_amount'] or 0
        context['total_entries'] = aggregates['total_entries'] or 0

        return context


class ProjectBudgetReportView(TeamLeadRequiredMixin, TemplateView):
    """Project budget analysis report"""
    template_name = 'reports/project_summary.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        form = ProjectBudgetFilterForm(self.request.GET)
        context['form'] = form

        # Base queryset
        queryset = Project.objects.all()

        # Filter based on user role
        if self.request.user.is_freelancer:
            queryset = queryset.filter(assigned_freelancers=self.request.user)

        # Apply filters
        if form.is_valid():
            if form.cleaned_data.get('start_date'):
                queryset = queryset.filter(start_date__gte=form.cleaned_data['start_date'])
            if form.cleaned_data.get('end_date'):
                queryset = queryset.filter(end_date__lte=form.cleaned_data['end_date'])
            if form.cleaned_data.get('project'):
                queryset = queryset.filter(pk=form.cleaned_data['project'].pk)
            if form.cleaned_data.get('client'):
                queryset = queryset.filter(client=form.cleaned_data['client'])
            if form.cleaned_data.get('status'):
                queryset = queryset.filter(status=form.cleaned_data['status'])

        # Prepare project data with budget calculations
        projects_data = []
        for project in queryset:
            hours_used = project.get_hours_used()
            budget_used = project.get_budget_used()
            hours_remaining = project.get_hours_remaining()
            budget_remaining = project.get_budget_remaining()
            budget_percentage = project.get_budget_percentage()

            # Calculate variance
            hours_variance = hours_remaining
            budget_variance = budget_remaining

            projects_data.append({
                'project': project,
                'hours_used': hours_used,
                'budget_used': budget_used,
                'hours_remaining': hours_remaining,
                'budget_remaining': budget_remaining,
                'budget_percentage': budget_percentage,
                'hours_variance': hours_variance,
                'budget_variance': budget_variance,
                'is_over_budget': budget_percentage > 100,
            })

        context['projects_data'] = projects_data
        context['total_projects'] = len(projects_data)

        return context


class UserActivityReportView(TeamLeadRequiredMixin, TemplateView):
    """User activity and productivity report"""
    template_name = 'reports/user_activity.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        form = UserActivityFilterForm(self.request.GET, user=self.request.user)
        context['form'] = form

        # Base queryset for users
        users_queryset = User.objects.filter(is_active=True)
        if self.request.user.is_freelancer:
            users_queryset = users_queryset.filter(pk=self.request.user.pk)
        elif self.request.user.is_team_lead:
            users_queryset = users_queryset.filter(
                Q(pk=self.request.user.pk) | Q(team_lead=self.request.user)
            )

        # Apply user filter
        if form.is_valid() and form.cleaned_data.get('user'):
            users_queryset = users_queryset.filter(pk=form.cleaned_data['user'].pk)

        # Date range filter
        entries_queryset = TimeEntry.objects.filter(is_active=True)
        if form.is_valid():
            if form.cleaned_data.get('start_date'):
                entries_queryset = entries_queryset.filter(date__gte=form.cleaned_data['start_date'])
            if form.cleaned_data.get('end_date'):
                entries_queryset = entries_queryset.filter(date__lte=form.cleaned_data['end_date'])

        # Calculate user activity data
        users_data = []
        for user in users_queryset:
            user_entries = entries_queryset.filter(user=user)
            aggregates = user_entries.aggregate(
                total_hours=Sum('hours'),
                total_amount=Sum('billable_amount'),
                total_entries=Count('id'),
                approved_entries=Count('id', filter=Q(status='APPROVED')),
                pending_entries=Count('id', filter=Q(status='SUBMITTED')),
            )

            users_data.append({
                'user': user,
                'total_hours': aggregates['total_hours'] or 0,
                'total_amount': aggregates['total_amount'] or 0,
                'total_entries': aggregates['total_entries'] or 0,
                'approved_entries': aggregates['approved_entries'] or 0,
                'pending_entries': aggregates['pending_entries'] or 0,
            })

        # Sort by total hours (descending)
        users_data.sort(key=lambda x: x['total_hours'], reverse=True)

        context['users_data'] = users_data
        context['total_users'] = len(users_data)

        return context


class BillingSummaryReportView(TeamLeadRequiredMixin, TemplateView):
    """Billing summary report with project billing rules"""

    template_name = 'reports/billing_summary.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        form = BillingSummaryFilterForm(self.request.GET)
        context['form'] = form

        projects = Project.objects.select_related('client')

        if self.request.user.is_freelancer:
            projects = projects.filter(assigned_freelancers=self.request.user)

        if form.is_valid():
            if form.cleaned_data.get('project'):
                projects = projects.filter(pk=form.cleaned_data['project'].pk)
            if form.cleaned_data.get('client'):
                projects = projects.filter(client=form.cleaned_data['client'])
            if form.cleaned_data.get('status'):
                projects = projects.filter(status=form.cleaned_data['status'])

        start_date = form.cleaned_data.get('start_date') if form.is_valid() else None
        end_date = form.cleaned_data.get('end_date') if form.is_valid() else None

        entries = TimeEntry.objects.filter(is_active=True, status='APPROVED')
        if start_date:
            entries = entries.filter(date__gte=start_date)
        if end_date:
            entries = entries.filter(date__lte=end_date)

        hours_by_project = entries.values('project_id').annotate(total_hours=Sum('hours'))
        hours_lookup = {row['project_id']: row['total_hours'] or 0 for row in hours_by_project}

        billing_rows = []
        total_amount = 0
        total_hours = 0

        for project in projects:
            hours_logged = hours_lookup.get(project.id, 0)
            uses_hourly_rate = project.hourly_rate is not None
            if uses_hourly_rate:
                billing_amount = hours_logged * project.hourly_rate
            else:
                if start_date and end_date:
                    if project.start_date and start_date <= project.start_date <= end_date:
                        billing_amount = project.budget_amount or 0
                    else:
                        billing_amount = 0
                else:
                    billing_amount = project.budget_amount or 0

            if start_date or end_date:
                if uses_hourly_rate and not hours_logged:
                    continue
                if not uses_hourly_rate and not billing_amount:
                    continue

            billing_rows.append({
                'project': project,
                'hours_logged': hours_logged,
                'hourly_rate': project.hourly_rate,
                'billing_amount': billing_amount,
                'uses_hourly_rate': uses_hourly_rate,
            })

            total_amount += billing_amount
            total_hours += hours_logged

        context['billing_rows'] = billing_rows
        context['total_projects'] = len(billing_rows)
        context['total_hours'] = total_hours
        context['total_amount'] = total_amount
        return context


# Excel Export Views
class ExportTimeSummaryView(TimeSummaryReportView):
    """Export time summary report to Excel"""

    def get(self, request, *args, **kwargs):
        context = self.get_context_data(**kwargs)
        entries = context['entries']

        # Generate Excel file
        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename="time_summary_{datetime.now().strftime("%Y%m%d")}.xlsx"'

        export_time_entries_to_excel(entries, response)
        return response


class ExportProjectSummaryView(ProjectBudgetReportView):
    """Export project budget summary to Excel"""

    def get(self, request, *args, **kwargs):
        context = self.get_context_data(**kwargs)
        projects_data = context['projects_data']

        # Generate Excel file
        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename="project_summary_{datetime.now().strftime("%Y%m%d")}.xlsx"'

        export_project_summary_to_excel(projects_data, response)
        return response


class ExportUserActivityView(UserActivityReportView):
    """Export user activity report to Excel"""

    def get(self, request, *args, **kwargs):
        context = self.get_context_data(**kwargs)
        users_data = context['users_data']

        # Generate Excel file
        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = f'attachment; filename="user_activity_{datetime.now().strftime("%Y%m%d")}.xlsx"'

        export_user_activity_to_excel(users_data, response)
        return response
