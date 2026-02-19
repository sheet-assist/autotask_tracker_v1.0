from decimal import Decimal

from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView, ListView, CreateView, UpdateView, DeleteView, DetailView
from django.views import View
from django.utils.decorators import method_decorator
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.contrib import messages
from django.utils import timezone
from datetime import timedelta
from django.db.models import Sum, Q, Count
from apps.accounts.mixins import TeamLeadRequiredMixin
from .models import TimeEntry, Comment
from .forms import TimeEntryForm, CommentForm
from apps.projects.models import Project, ProjectAssignment


@method_decorator(login_required, name='dispatch')
class DashboardView(TemplateView):
    """Main dashboard view - Team overview."""
    template_name = 'timetracker/dashboard.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        assignment_filter = 'primary'
        today = timezone.localdate()
        tomorrow = today + timedelta(days=1)
        start_of_week = today - timedelta(days=today.weekday())
        start_of_last_week = start_of_week - timedelta(days=7)
        end_of_last_week = start_of_week - timedelta(days=1)
        start_of_month = today.replace(day=1)
        start_of_last_month = (start_of_month - timedelta(days=1)).replace(day=1)
        end_of_last_month = start_of_month - timedelta(days=1)

        user_hours = TimeEntry.objects.filter(user=user, status='APPROVED', is_active=True)
        context['hours_this_week'] = user_hours.filter(date__gte=start_of_week, date__lte=today).aggregate(Sum('hours'))['hours__sum'] or 0
        context['hours_last_week'] = user_hours.filter(date__gte=start_of_last_week, date__lte=end_of_last_week).aggregate(Sum('hours'))['hours__sum'] or 0
        context['hours_this_month'] = user_hours.filter(date__gte=start_of_month, date__lte=today).aggregate(Sum('hours'))['hours__sum'] or 0
        context['hours_last_month'] = user_hours.filter(date__gte=start_of_last_month, date__lte=end_of_last_month).aggregate(Sum('hours'))['hours__sum'] or 0

        def calculate_billing_total(period_start, period_end, project_queryset=None):
            time_entries = TimeEntry.objects.filter(
                status='APPROVED',
                is_active=True,
                date__gte=period_start,
                date__lte=period_end,
            )
            if project_queryset is None:
                project_queryset = Project.objects.all()
            projects = project_queryset.values('id', 'hourly_rate', 'budget_amount', 'start_date')
            project_ids = [row['id'] for row in projects]
            if not project_ids:
                return Decimal('0.00')

            hours_by_project = (
                time_entries.filter(project_id__in=project_ids)
                .values('project_id')
                .annotate(hours=Sum('hours'))
            )
            hours_lookup = {row['project_id']: row['hours'] or Decimal('0.00') for row in hours_by_project}

            total = Decimal('0.00')
            for project in projects:
                project_id = project['id']
                hourly_rate = project['hourly_rate']
                if hourly_rate is not None:
                    total += hours_lookup.get(project_id, Decimal('0.00')) * hourly_rate
                else:
                    if project['start_date'] and period_start <= project['start_date'] <= period_end:
                        total += project['budget_amount'] or Decimal('0.00')
            return total

        context['assignment_filter'] = assignment_filter

        # Team overview stats
        if user.is_admin:
            context['pending_approvals'] = TimeEntry.objects.pending_approval().count()
            active_projects = Project.objects.filter(status='ACTIVE').exclude(work_status='DONE')
            context['active_projects_count'] = active_projects.count()
            context['active_projects_urgent_count'] = active_projects.filter(priority='URGENT').count()
            context['active_projects_escalated_count'] = active_projects.filter(priority='ESCALATED').count()
            context['active_projects_moderate_count'] = active_projects.filter(priority='MODERATE').count()
            context['active_projects_normal_count'] = active_projects.filter(priority='NORMAL').count()
            context['recent_entries'] = TimeEntry.objects.filter(is_active=True).select_related(
                'user',
                'project'
            ).order_by('-created_at')[:10]
            # Active projects with team members
            context['active_projects'] = active_projects.prefetch_related('assigned_freelancers').order_by('name')
            context['billing_this_week'] = calculate_billing_total(start_of_week, today)
            context['billing_last_week'] = calculate_billing_total(start_of_last_week, end_of_last_week)
            context['billing_this_month'] = calculate_billing_total(start_of_month, today)
            context['billing_last_month'] = calculate_billing_total(start_of_last_month, end_of_last_month)
            context['active_projects_billing_total'] = calculate_billing_total(
                start_of_month,
                today,
                project_queryset=active_projects,
            )
            # Team workload - users with count of active projects (excluding DONE status)
            from apps.accounts.models import User
            context['primary_owner_count'] = User.objects.filter(
                is_active=True,
                project_assignments__is_primary=True
            ).exclude(
                project_assignments__project__work_status='DONE'
            ).distinct().count()
            context['primary_due_today_count'] = ProjectAssignment.objects.filter(
                is_primary=True,
                project__due_date=today
            ).exclude(project__work_status='DONE').count()
            context['primary_owner_counts'] = context.get('team_workload', [])
            
            
            context['primary_due_tomorrow_count'] = ProjectAssignment.objects.filter(
                is_primary=True,
                project__due_date=tomorrow
            ).exclude(project__work_status='DONE').count()
            context['primary_overdue_count'] = ProjectAssignment.objects.filter(
                is_primary=True,
                project__due_date__lt=today
            ).exclude(project__work_status='DONE').count()
            context['team_workload'] = User.objects.filter(
                is_active=True
            ).annotate(
                primary_project_count=Count(
                    'project_assignments__project',
                    distinct=True,
                    filter=Q(project_assignments__is_primary=True) & ~Q(project_assignments__project__work_status='DONE')
                ),
                secondary_project_count=Count(
                    'project_assignments__project',
                    distinct=True,
                    filter=Q(project_assignments__is_primary=False) & ~Q(project_assignments__project__work_status='DONE')
                ),
                due_today_count=Count(
                    'project_assignments__project',
                    distinct=True,
                    filter=Q(project_assignments__project__due_date=today) & ~Q(project_assignments__project__work_status='DONE')
                ),
                due_today_primary_count=Count(
                    'project_assignments__project',
                    distinct=True,
                    filter=Q(project_assignments__project__due_date=today) & Q(project_assignments__is_primary=True) & ~Q(project_assignments__project__work_status='DONE')
                ),
                due_today_secondary_count=Count(
                    'project_assignments__project',
                    distinct=True,
                    filter=Q(project_assignments__project__due_date=today) & Q(project_assignments__is_primary=False) & ~Q(project_assignments__project__work_status='DONE')
                ),
                due_tomorrow_count=Count(
                    'project_assignments__project',
                    distinct=True,
                    filter=Q(project_assignments__project__due_date=tomorrow) & ~Q(project_assignments__project__work_status='DONE')
                ),
                due_tomorrow_primary_count=Count(
                    'project_assignments__project',
                    distinct=True,
                    filter=Q(project_assignments__project__due_date=tomorrow) & Q(project_assignments__is_primary=True) & ~Q(project_assignments__project__work_status='DONE')
                ),
                due_tomorrow_secondary_count=Count(
                    'project_assignments__project',
                    distinct=True,
                    filter=Q(project_assignments__project__due_date=tomorrow) & Q(project_assignments__is_primary=False) & ~Q(project_assignments__project__work_status='DONE')
                ),
                urgent_count=Count(
                    'project_assignments__project',
                    distinct=True,
                    filter=Q(project_assignments__project__priority='URGENT') & ~Q(project_assignments__project__work_status='DONE')
                ),
                escalated_count=Count(
                    'project_assignments__project',
                    distinct=True,
                    filter=Q(project_assignments__project__priority='ESCALATED') & ~Q(project_assignments__project__work_status='DONE')
                ),
                overdue_count=Count(
                    'project_assignments__project',
                    distinct=True,
                    filter=Q(project_assignments__project__due_date__lt=today) & ~Q(project_assignments__project__work_status='DONE')
                ),
                total_hours_all=Sum(
                    'time_entries__hours',
                    filter=Q(time_entries__is_active=True)
                ),
                total_hours=Sum(
                    'time_entries__hours',
                    filter=Q(time_entries__status='APPROVED') & Q(time_entries__is_active=True)
                )
            ).filter(
                Q(primary_project_count__gt=0) | Q(secondary_project_count__gt=0)
            ).order_by('-primary_project_count', '-secondary_project_count', 'first_name', 'username')
        elif user.is_team_lead:
            # Team lead sees their team's pending entries
            team_members = user.team_members.all()
            context['pending_approvals'] = TimeEntry.objects.filter(
                user__in=team_members,
                status='SUBMITTED',
                is_active=True
            ).count()
            active_projects = user.assigned_projects.filter(status='ACTIVE').exclude(work_status='DONE')
            context['active_projects_count'] = active_projects.count()
            context['active_projects_urgent_count'] = active_projects.filter(priority='URGENT').count()
            context['active_projects_escalated_count'] = active_projects.filter(priority='ESCALATED').count()
            context['active_projects_moderate_count'] = active_projects.filter(priority='MODERATE').count()
            context['active_projects_normal_count'] = active_projects.filter(priority='NORMAL').count()
            context['recent_entries'] = TimeEntry.objects.filter(
                Q(user=user) | Q(user__in=team_members),
                is_active=True
            ).select_related('user', 'project').order_by('-created_at')[:10]
            # Active projects assigned to team lead
            context['active_projects'] = active_projects.prefetch_related('assigned_freelancers').order_by('name')
            context['primary_owner_count'] = ProjectAssignment.objects.filter(
                freelancer=user,
                is_primary=True
            ).exclude(project__work_status='DONE').count()
            context['primary_due_today_count'] = ProjectAssignment.objects.filter(
                freelancer=user,
                is_primary=True,
                project__due_date=today
            ).exclude(project__work_status='DONE').count()
            context['primary_due_tomorrow_count'] = ProjectAssignment.objects.filter(
                freelancer=user,
                is_primary=True,
                project__due_date=tomorrow
            ).exclude(project__work_status='DONE').count()
            context['primary_overdue_count'] = ProjectAssignment.objects.filter(
                freelancer=user,
                is_primary=True,
                project__due_date__lt=today
            ).exclude(project__work_status='DONE').count()
        else:
            # Freelancers see their own data
            context['my_draft_entries'] = user.time_entries.filter(status='DRAFT', is_active=True).count()
            context['my_pending_entries'] = user.time_entries.filter(status='SUBMITTED', is_active=True).count()
            active_projects = user.assigned_projects.filter(status='ACTIVE').exclude(work_status='DONE')
            context['active_projects_count'] = active_projects.count()
            context['active_projects_urgent_count'] = active_projects.filter(priority='URGENT').count()
            context['active_projects_escalated_count'] = active_projects.filter(priority='ESCALATED').count()
            context['active_projects_moderate_count'] = active_projects.filter(priority='MODERATE').count()
            context['active_projects_normal_count'] = active_projects.filter(priority='NORMAL').count()
            context['recent_entries'] = user.time_entries.filter(is_active=True).select_related(
                'project'
            ).order_by('-created_at')[:10]
            # Active projects assigned to freelancer
            context['active_projects'] = active_projects.prefetch_related('assigned_freelancers').order_by('name')
            context['primary_owner_count'] = ProjectAssignment.objects.filter(
                freelancer=user,
                is_primary=True
            ).exclude(project__work_status='DONE').count()
            context['primary_due_today_count'] = ProjectAssignment.objects.filter(
                freelancer=user,
                is_primary=True,
                project__due_date=today
            ).exclude(project__work_status='DONE').count()
            context['primary_due_tomorrow_count'] = ProjectAssignment.objects.filter(
                freelancer=user,
                is_primary=True,
                project__due_date=tomorrow
            ).exclude(project__work_status='DONE').count()
            context['primary_overdue_count'] = ProjectAssignment.objects.filter(
                freelancer=user,
                is_primary=True,
                project__due_date__lt=today
            ).exclude(project__work_status='DONE').count()

        # Add work status choices for status update dropdowns
        context['work_status_choices'] = Project.WorkStatus.choices

        return context


class TimeEntryListView(LoginRequiredMixin, ListView):
    """List time entries."""
    model = TimeEntry
    template_name = 'timetracker/timeentry_list.html'
    context_object_name = 'time_entries'
    paginate_by = 20

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        from apps.accounts.models import User

        user_id = self.request.GET.get('user')
        project_id = self.request.GET.get('project')
        status = self.request.GET.get('status')
        month = self.request.GET.get('month')
        year = self.request.GET.get('year')

        context['selected_filters'] = {
            'user': user_id or '',
            'project': project_id or '',
            'status': status or '',
            'month': month or '',
            'year': year or '',
        }

        # User choices
        if user.is_admin:
            context['user_choices'] = User.objects.filter(is_active=True).order_by('first_name', 'username')
        elif user.is_team_lead:
            context['user_choices'] = User.objects.filter(
                Q(pk=user.pk) | Q(team_lead=user),
                is_active=True
            ).order_by('first_name', 'username')
        else:
            context['user_choices'] = User.objects.filter(pk=user.pk)

        # Project choices based on visible entries
        visible_projects = Project.objects.filter(
            time_entries__in=self.get_queryset()
        ).distinct().order_by('name')
        context['project_choices'] = visible_projects

        # Add filtered user info if filtering by user
        if user_id:
            try:
                context['filtered_user'] = User.objects.get(pk=user_id)
            except User.DoesNotExist:
                pass

        context['current_year'] = timezone.localdate().year
        return context

    def get_queryset(self):
        user = self.request.user

        # Base queryset
        if user.is_admin:
            queryset = TimeEntry.objects.filter(is_active=True)
        elif user.is_team_lead:
            # Team lead sees their entries + their team's entries
            team_members = user.team_members.all()
            queryset = TimeEntry.objects.filter(Q(user=user) | Q(user__in=team_members), is_active=True)
        else:
            queryset = user.time_entries.filter(is_active=True)

        queryset = queryset.select_related('user', 'project', 'approved_by')

        # Filters
        status = self.request.GET.get('status')
        if status:
            queryset = queryset.filter(status=status)

        project = self.request.GET.get('project')
        if project:
            queryset = queryset.filter(project_id=project)

        # Filter by user
        user_id = self.request.GET.get('user')
        if user_id:
            if user.is_admin:
                queryset = queryset.filter(user_id=user_id)
            elif user.is_team_lead:
                team_ids = list(user.team_members.values_list('id', flat=True)) + [user.id]
                if int(user_id) in team_ids:
                    queryset = queryset.filter(user_id=user_id)
            else:
                if str(user.id) == str(user_id):
                    queryset = queryset.filter(user_id=user_id)

        # Filter by month and year (default to current year)
        year = self.request.GET.get('year')
        if not year:
            year = str(timezone.localdate().year)
        if year.isdigit():
            queryset = queryset.filter(date__year=int(year))

        month = self.request.GET.get('month')
        if month and month.isdigit():
            queryset = queryset.filter(date__month=int(month))

        return queryset.order_by('-date', '-created_at')


class TimeEntryDetailView(LoginRequiredMixin, DetailView):
    """View time entry details with comments."""
    model = TimeEntry
    template_name = 'timetracker/timeentry_detail.html'
    context_object_name = 'entry'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['comments'] = self.object.comments.select_related('created_by').all()
        context['comment_form'] = CommentForm()
        return context

    def get_queryset(self):
        return TimeEntry.objects.filter(is_active=True)


class TimeEntryCreateView(LoginRequiredMixin, CreateView):
    """Create a new time entry."""
    model = TimeEntry
    form_class = TimeEntryForm
    template_name = 'timetracker/timeentry_form.html'
    success_url = reverse_lazy('timetracker:timeentry_list')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def get_initial(self):
        initial = super().get_initial()
        project_id = self.request.GET.get('project')
        if project_id:
            user = self.request.user
            if user.is_admin:
                project_queryset = Project.objects.active()
            else:
                project_queryset = user.assigned_projects.filter(status='ACTIVE')
            try:
                initial['project'] = project_queryset.get(pk=project_id)
            except Project.DoesNotExist:
                pass
        return initial

    def form_valid(self, form):
        form.instance.user = self.request.user
        form.instance.hourly_rate = self.request.user.hourly_rate
        if 'submit_for_approval' in self.request.POST:
            form.instance.status = 'SUBMITTED'
            messages.success(self.request, 'Time entry saved and submitted for approval!')
        else:
            messages.success(self.request, 'Time entry created successfully!')
        return super().form_valid(form)


class TimeEntryUpdateView(LoginRequiredMixin, UpdateView):
    """Update a time entry (only DRAFT entries)."""
    model = TimeEntry
    form_class = TimeEntryForm
    template_name = 'timetracker/timeentry_form.html'
    success_url = reverse_lazy('timetracker:timeentry_list')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def get_queryset(self):
        user = self.request.user
        if user.is_admin:
            return TimeEntry.objects.filter(is_active=True)
        # Allow owner to edit any non-approved entry
        return TimeEntry.objects.filter(user=user, is_active=True).exclude(status='APPROVED')

    def form_valid(self, form):
        if (
            'submit_for_approval' in self.request.POST
            and form.instance.user_id == self.request.user.id
            and form.instance.status == 'DRAFT'
        ):
            form.instance.status = 'SUBMITTED'
            messages.success(self.request, 'Time entry updated and submitted for approval!')
        else:
            messages.success(self.request, 'Time entry updated successfully!')
        return super().form_valid(form)


class TimeEntryDeleteView(LoginRequiredMixin, DeleteView):
    """Delete a time entry (only DRAFT entries)."""
    model = TimeEntry
    template_name = 'timetracker/timeentry_confirm_delete.html'
    success_url = reverse_lazy('timetracker:timeentry_list')

    def get_queryset(self):
        # Only allow deleting DRAFT entries by the owner
        return TimeEntry.objects.filter(user=self.request.user, status='DRAFT', is_active=True)

    def delete(self, request, *args, **kwargs):
        messages.success(request, 'Time entry deleted successfully!')
        return super().delete(request, *args, **kwargs)


class TimeEntrySubmitView(LoginRequiredMixin, View):
    """Submit a time entry for approval."""

    def post(self, request, pk):
        entry = get_object_or_404(TimeEntry, pk=pk, user=request.user, status='DRAFT', is_active=True)
        entry.status = 'SUBMITTED'
        entry.save()
        messages.success(request, f'Time entry submitted for approval!')
        return redirect('timetracker:timeentry_list')


class TimeEntryDeactivateView(LoginRequiredMixin, View):
    """Soft-delete a time entry (admin only)."""

    def post(self, request, pk):
        if not request.user.is_admin:
            messages.error(request, 'You do not have permission to remove time entries.')
            return redirect('timetracker:timeentry_list')

        entry = get_object_or_404(TimeEntry, pk=pk, is_active=True)
        entry.is_active = False
        entry.save(update_fields=['is_active'])
        messages.success(request, 'Time entry removed from active calculations.')
        return redirect('timetracker:timeentry_list')


class TimeEntryApprovalListView(TeamLeadRequiredMixin, ListView):
    """List time entries pending approval (team leads and admins)."""
    model = TimeEntry
    template_name = 'timetracker/timeentry_approval.html'
    context_object_name = 'time_entries'
    paginate_by = 20

    def get_queryset(self):
        user = self.request.user

        if user.is_admin:
            queryset = TimeEntry.objects.filter(status='SUBMITTED', is_active=True)
        elif user.is_team_lead:
            team_members = user.team_members.all()
            queryset = TimeEntry.objects.filter(user__in=team_members, status='SUBMITTED', is_active=True)
        else:
            queryset = TimeEntry.objects.none()

        return queryset.select_related('user', 'project').order_by('-date')


class TimeEntryApproveView(TeamLeadRequiredMixin, View):
    """Approve a time entry."""

    def post(self, request, pk):
        user = request.user

        if user.is_admin:
            entry = get_object_or_404(TimeEntry, pk=pk, status='SUBMITTED', is_active=True)
        elif user.is_team_lead:
            team_members = user.team_members.all()
            entry = get_object_or_404(TimeEntry, pk=pk, user__in=team_members, status='SUBMITTED', is_active=True)
        else:
            messages.error(request, 'You do not have permission to approve time entries.')
            return redirect('timetracker:dashboard')

        entry.status = 'APPROVED'
        entry.approved_by = user
        entry.approved_at = timezone.now()
        entry.save()

        messages.success(request, f'Time entry for {entry.user.get_full_name_or_username()} approved!')
        return redirect('timetracker:approval_list')


class TimeEntryRejectView(TeamLeadRequiredMixin, View):
    """Reject a time entry."""

    def post(self, request, pk):
        user = request.user

        if user.is_admin:
            entry = get_object_or_404(TimeEntry, pk=pk, status='SUBMITTED', is_active=True)
        elif user.is_team_lead:
            team_members = user.team_members.all()
            entry = get_object_or_404(TimeEntry, pk=pk, user__in=team_members, status='SUBMITTED', is_active=True)
        else:
            messages.error(request, 'You do not have permission to reject time entries.')
            return redirect('timetracker:dashboard')

        entry.status = 'REJECTED'
        entry.approved_by = user
        entry.approved_at = timezone.now()
        entry.save()

        messages.warning(request, f'Time entry for {entry.user.get_full_name_or_username()} rejected!')
        return redirect('timetracker:approval_list')


class CommentCreateView(LoginRequiredMixin, CreateView):
    """Add a comment to a time entry."""
    model = Comment
    form_class = CommentForm

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        form.instance.time_entry_id = self.kwargs.get('entry_pk')
        messages.success(self.request, 'Comment added successfully!')
        return super().form_valid(form)

    def get_success_url(self):
        return reverse_lazy('timetracker:timeentry_detail', kwargs={'pk': self.kwargs.get('entry_pk')})
