from decimal import Decimal
from datetime import timedelta, datetime

from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q, Sum
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DetailView
from django.views import View
from django.shortcuts import get_object_or_404, redirect
from django.contrib import messages
from django.utils.dateparse import parse_date
from django.utils import timezone
from django.http import HttpResponse
from apps.accounts.mixins import AdminRequiredMixin, TeamLeadRequiredMixin
from apps.clients.models import Client
from apps.timetracker.models import TimeEntry
from .models import Project
from .forms import ProjectForm
from .utils import export_project_billing_to_excel


class ProjectListView(LoginRequiredMixin, ListView):
    """List all projects."""
    model = Project
    template_name = 'projects/project_list.html'
    context_object_name = 'projects'
    paginate_by = 20

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['work_status_choices'] = Project.WorkStatus.choices
        # Add filtered user info if filtering by user
        user_id = self.request.GET.get('user')
        if user_id and self.request.user.is_admin:
            from apps.accounts.models import User
            try:
                context['filtered_user'] = User.objects.get(pk=user_id)
            except User.DoesNotExist:
                pass
        return context

    def get_queryset(self):
        queryset = Project.objects.select_related('client').prefetch_related('assigned_freelancers')

        # Filter by user's assigned projects if not admin
        if not self.request.user.is_admin:
            queryset = queryset.filter(assigned_freelancers=self.request.user)

        # Search
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(name__icontains=search) | queryset.filter(client__name__icontains=search)

        # Filter by status
        status = self.request.GET.get('status')
        if status:
            queryset = queryset.filter(status=status)

        # Filter by assigned user (for admin viewing team workload)
        user_id = self.request.GET.get('user')
        if user_id and self.request.user.is_admin:
            queryset = queryset.filter(assigned_freelancers__id=user_id)

        # Filter by work status
        work_status = self.request.GET.get('work_status')
        if work_status:
            queryset = queryset.filter(work_status=work_status)

        # Filter by due date window
        due_filter = self.request.GET.get('due')
        if due_filter:
            today = timezone.localdate()
            if due_filter == 'today':
                queryset = queryset.filter(due_date=today)
            elif due_filter == 'tomorrow':
                queryset = queryset.filter(due_date=today + timedelta(days=1))
            elif due_filter == 'overdue':
                queryset = queryset.filter(due_date__lt=today)

        # Filter by priority
        priority = self.request.GET.get('priority')
        priority_values = {choice[0] for choice in Project.Priority.choices}
        if priority in priority_values:
            queryset = queryset.filter(priority=priority)

        return queryset


class ProjectDetailView(LoginRequiredMixin, DetailView):
    """View project details with budget tracking."""
    model = Project
    template_name = 'projects/project_detail.html'
    context_object_name = 'project'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['time_entries'] = self.object.time_entries.select_related('user').order_by('-date')[:10]
        context['budget_percentage'] = self.object.get_budget_percentage()
        context['hours_used'] = self.object.get_hours_used()
        context['budget_used'] = self.object.get_budget_used()
        context['docs_folder'] = self.object.docs_folder
        context['delivery_folder'] = self.object.delivery_folder
        return context


class ProjectCreateView(AdminRequiredMixin, CreateView):
    """Create a new project (admin only)."""
    model = Project
    form_class = ProjectForm
    template_name = 'projects/project_form.html'
    success_url = reverse_lazy('projects:project_list')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        messages.success(self.request, f'Project "{form.instance.name}" created successfully!')
        return super().form_valid(form)


class ProjectUpdateView(TeamLeadRequiredMixin, UpdateView):
    """Update an existing project (admin/team lead)."""
    model = Project
    form_class = ProjectForm
    template_name = 'projects/project_form.html'
    success_url = reverse_lazy('projects:project_list')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        messages.success(self.request, f'Project "{form.instance.name}" updated successfully!')
        return super().form_valid(form)


class ProjectWorkStatusUpdateView(LoginRequiredMixin, View):
    """Quick update of project work status (for assigned freelancers)."""

    def post(self, request, pk):
        project = get_object_or_404(Project, pk=pk)
        new_status = request.POST.get('work_status')

        # Check if user is assigned to this project or is admin/team lead
        if not (request.user.is_admin or
                request.user.is_team_lead or
                project.assigned_freelancers.filter(pk=request.user.pk).exists()):
            messages.error(request, 'You are not authorized to update this project status.')
            return redirect('timetracker:dashboard')

        # Validate the new status
        valid_statuses = [choice[0] for choice in Project.WorkStatus.choices]
        if new_status not in valid_statuses:
            messages.error(request, 'Invalid work status.')
            return redirect('timetracker:dashboard')

        # Update the status
        old_status = project.get_work_status_display()
        project.work_status = new_status
        project.save()

        messages.success(
            request,
            f'Project "{project.name}" status updated from {old_status} to {project.get_work_status_display()}!'
        )

        # Redirect to where the user came from, or dashboard as fallback
        return redirect(request.META.get('HTTP_REFERER', 'timetracker:dashboard'))


class ProjectBillingListView(AdminRequiredMixin, ListView):
    """Admin-only view for project billing summary."""

    model = Project
    template_name = 'projects/project_billing.html'
    context_object_name = 'projects'
    paginate_by = 25

    def _build_billing_projects(self, projects):
        billing_projects = []
        for project in projects:
            hours_logged = project.hours_logged or Decimal('0.00')
            uses_hourly_rate = project.hourly_rate is not None
            if uses_hourly_rate:
                billing_amount = hours_logged * project.hourly_rate
            else:
                billing_amount = project.budget_amount or Decimal('0.00')

            billing_projects.append(
                {
                    'id': project.id,
                    'name': project.name,
                    'client_name': project.client.name,
                    'hours_logged': hours_logged,
                    'hourly_rate': project.hourly_rate,
                    'uses_hourly_rate': uses_hourly_rate,
                    'billing_amount': billing_amount,
                    'work_status': project.get_work_status_display(),
                    'work_status_code': project.work_status,
                    'status': project.get_status_display(),
                    'status_code': project.status,
                }
            )
        return billing_projects

    def _get_period_filter(self):
        today = timezone.localdate()
        week_start = today - timedelta(days=today.weekday())
        month_start = today.replace(day=1)
        start_date = parse_date(self.request.GET.get('start_date') or '')
        end_date = parse_date(self.request.GET.get('end_date') or '')

        period_start = start_date
        period_end = end_date
        return {
            'today': today,
            'week_start': week_start,
            'month_start': month_start,
            'start_date': start_date,
            'end_date': end_date,
            'period_start': period_start,
            'period_end': period_end,
        }

    def get_queryset(self):
        self.period_filter = self._get_period_filter()
        self.selected_status = self.request.GET.get('status') or Project.Status.ACTIVE
        self.selected_client = self.request.GET.get('client') or ''
        self.selected_work_statuses = [
            status for status in self.request.GET.getlist('work_status') if status
        ]

        queryset = Project.objects.select_related('client')

        if self.selected_status != 'ALL':
            queryset = queryset.filter(status=self.selected_status)

        if self.selected_client:
            queryset = queryset.filter(client_id=self.selected_client)

        if self.selected_work_statuses:
            queryset = queryset.filter(work_status__in=self.selected_work_statuses)

        period_start = self.period_filter['period_start']
        period_end = self.period_filter['period_end']
        today = self.period_filter['today']
        if period_start and period_end:
            queryset = queryset.filter(start_date__gte=period_start, start_date__lte=period_end)

        time_filter = Q(time_entries__status='APPROVED', time_entries__is_active=True)
        if period_start and period_end:
            time_filter &= Q(time_entries__date__gte=period_start, time_entries__date__lte=period_end)

        return (
            queryset.annotate(hours_logged=Sum('time_entries__hours', filter=time_filter))
            .order_by('name')
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        projects_page = context['projects']

        billing_projects = self._build_billing_projects(projects_page)

        today = self.period_filter['today']
        week_start = self.period_filter['week_start']
        month_start = self.period_filter['month_start']
        period_start = self.period_filter['period_start']
        period_end = self.period_filter['period_end']

        filtered_projects = list(
            self.get_queryset().values(
                'id',
                'hourly_rate',
                'budget_amount',
                'start_date',
                'hours_logged',
            )
        )
        project_ids = [row['id'] for row in filtered_projects]

        week_hours = {}
        month_hours = {}
        if project_ids:
            week_agg = (
                TimeEntry.objects.filter(
                    status='APPROVED',
                    is_active=True,
                    date__gte=week_start,
                    date__lte=today,
                    project_id__in=project_ids,
                )
                .values('project_id')
                .annotate(hours=Sum('hours'))
            )
            month_agg = (
                TimeEntry.objects.filter(
                    status='APPROVED',
                    is_active=True,
                    date__gte=month_start,
                    date__lte=today,
                    project_id__in=project_ids,
                )
                .values('project_id')
                .annotate(hours=Sum('hours'))
            )

            week_hours = {row['project_id']: row['hours'] or Decimal('0.00') for row in week_agg}
            month_hours = {row['project_id']: row['hours'] or Decimal('0.00') for row in month_agg}

        week_total = Decimal('0.00')
        month_total = Decimal('0.00')
        filtered_total = Decimal('0.00')
        for project in filtered_projects:
            project_id = project['id']
            hourly_rate = project['hourly_rate']
            if hourly_rate is not None:
                week_total += week_hours.get(project_id, Decimal('0.00')) * hourly_rate
                month_total += month_hours.get(project_id, Decimal('0.00')) * hourly_rate
                filtered_total += (project['hours_logged'] or Decimal('0.00')) * hourly_rate
            else:
                if project['start_date'] and week_start <= project['start_date'] <= today:
                    week_total += project['budget_amount'] or Decimal('0.00')
                if project['start_date'] and month_start <= project['start_date'] <= today:
                    month_total += project['budget_amount'] or Decimal('0.00')
                filtered_total += project['budget_amount'] or Decimal('0.00')

        context['billing_projects'] = billing_projects
        context['week_total'] = week_total
        context['month_total'] = month_total
        context['filtered_total'] = filtered_total
        context['week_start'] = week_start
        context['today'] = today
        context['month_start'] = month_start
        context['clients'] = Client.objects.order_by('name')
        context['selected_status'] = self.selected_status
        context['selected_client'] = self.selected_client
        context['selected_work_statuses'] = self.selected_work_statuses
        context['work_status_choices'] = Project.WorkStatus.choices
        context['selected_start_date'] = period_start
        context['selected_end_date'] = period_end
        return context


class ProjectBillingExportView(ProjectBillingListView):
    """Export project billing list to Excel."""

    def get(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        billing_projects = self._build_billing_projects(queryset)

        response = HttpResponse(
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        response['Content-Disposition'] = (
            f'attachment; filename="project_billing_{datetime.now().strftime("%Y%m%d")}.xlsx"'
        )

        export_project_billing_to_excel(billing_projects, response)
        return response
