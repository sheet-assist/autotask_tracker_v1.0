from django.contrib.auth.views import LoginView, LogoutView
from django.contrib.auth.decorators import login_required
from django.views.generic import TemplateView, ListView, CreateView, UpdateView, DetailView
from django.views import View
from django.utils.decorators import method_decorator
from django.urls import reverse_lazy
from django.shortcuts import get_object_or_404, redirect
from django.contrib import messages
from django.db.models import Q, Count, Sum
from .models import User
from .forms import UserCreateForm, UserUpdateForm, PasswordResetForm, ProfileUpdateForm
from .mixins import AdminRequiredMixin


class UserLoginView(LoginView):
    """Custom login view."""
    template_name = 'accounts/login.html'
    redirect_authenticated_user = True


class UserLogoutView(LogoutView):
    """Custom logout view."""
    pass


@method_decorator(login_required, name='dispatch')
class ProfileView(TemplateView):
    """User profile view."""
    template_name = 'accounts/profile.html'


class UserListView(AdminRequiredMixin, ListView):
    """List all users (admin only)."""
    model = User
    template_name = 'accounts/user_list.html'
    context_object_name = 'users'
    paginate_by = 20

    def get_queryset(self):
        queryset = User.objects.all().select_related('team_lead')

        # Search
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(
                Q(username__icontains=search) |
                Q(first_name__icontains=search) |
                Q(last_name__icontains=search) |
                Q(email__icontains=search)
            )

        # Filter by role
        role = self.request.GET.get('role')
        if role:
            queryset = queryset.filter(role=role)

        # Filter by status
        status = self.request.GET.get('status')
        if status == 'active':
            queryset = queryset.filter(is_active=True)
        elif status == 'inactive':
            queryset = queryset.filter(is_active=False)

        return queryset.order_by('-date_joined')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['role_choices'] = User.Role.choices
        context['total_users'] = User.objects.count()
        context['active_users'] = User.objects.filter(is_active=True).count()
        return context


class UserDetailView(AdminRequiredMixin, DetailView):
    """View user details (admin only)."""
    model = User
    template_name = 'accounts/user_detail.html'
    context_object_name = 'user_obj'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.object

        # Get user statistics
        from apps.timetracker.models import TimeEntry
        time_entries = TimeEntry.objects.filter(user=user)

        context['stats'] = {
            'total_entries': time_entries.count(),
            'total_hours': time_entries.aggregate(Sum('hours'))['hours__sum'] or 0,
            'total_amount': time_entries.aggregate(Sum('billable_amount'))['billable_amount__sum'] or 0,
            'approved_entries': time_entries.filter(status='APPROVED').count(),
            'pending_entries': time_entries.filter(status='SUBMITTED').count(),
            'draft_entries': time_entries.filter(status='DRAFT').count(),
        }

        # Recent time entries
        context['recent_entries'] = time_entries.select_related('project').order_by('-date')[:10]

        # If team lead, show team members
        if user.role == User.Role.TEAM_LEAD:
            context['team_members'] = user.team_members.all()

        # If freelancer, show assigned projects
        if user.role == User.Role.FREELANCER:
            context['assigned_projects'] = user.assigned_projects.all()

        return context


class UserCreateView(AdminRequiredMixin, CreateView):
    """Create new user (admin only)."""
    model = User
    form_class = UserCreateForm
    template_name = 'accounts/user_form.html'
    success_url = reverse_lazy('accounts:user_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(
            self.request,
            f'User "{self.object.get_full_name_or_username()}" created successfully!'
        )
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form_title'] = 'Create New User'
        context['submit_text'] = 'Create User'
        return context


class UserUpdateView(AdminRequiredMixin, UpdateView):
    """Update existing user (admin only)."""
    model = User
    form_class = UserUpdateForm
    template_name = 'accounts/user_form.html'
    success_url = reverse_lazy('accounts:user_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(
            self.request,
            f'User "{self.object.get_full_name_or_username()}" updated successfully!'
        )
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form_title'] = f'Edit User: {self.object.get_full_name_or_username()}'
        context['submit_text'] = 'Update User'
        context['user_obj'] = self.object
        return context


class UserToggleActiveView(AdminRequiredMixin, View):
    """Toggle user active status (admin only)."""

    def post(self, request, pk):
        user = get_object_or_404(User, pk=pk)

        # Prevent deactivating yourself
        if user == request.user:
            messages.error(request, 'You cannot deactivate your own account.')
            return redirect('accounts:user_detail', pk=pk)

        # Prevent deactivating the last admin
        if user.is_admin and user.is_active:
            active_admins = User.objects.filter(role=User.Role.ADMIN, is_active=True).count()
            if active_admins <= 1:
                messages.error(request, 'Cannot deactivate the last active admin.')
                return redirect('accounts:user_detail', pk=pk)

        # Toggle status
        user.is_active = not user.is_active
        user.save()

        status = 'activated' if user.is_active else 'deactivated'
        messages.success(request, f'User "{user.get_full_name_or_username()}" {status} successfully!')

        return redirect('accounts:user_detail', pk=pk)


class UserResetPasswordView(AdminRequiredMixin, UpdateView):
    """Reset user password (admin only)."""
    model = User
    form_class = PasswordResetForm
    template_name = 'accounts/user_password_reset.html'

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs.pop('instance', None)  # PasswordResetForm is not a ModelForm
        return kwargs

    def get_success_url(self):
        return reverse_lazy('accounts:user_detail', kwargs={'pk': self.object.pk})

    def form_valid(self, form):
        user = self.object
        new_password = form.cleaned_data['new_password1']
        user.set_password(new_password)
        user.save()

        messages.success(
            self.request,
            f'Password for "{user.get_full_name_or_username()}" has been reset successfully!'
        )
        return redirect(self.get_success_url())

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['user_obj'] = self.object
        return context


class ProfileUpdateView(UpdateView):
    """Update own profile."""
    model = User
    form_class = ProfileUpdateForm
    template_name = 'accounts/profile_edit.html'
    success_url = reverse_lazy('accounts:profile')

    def get_object(self, queryset=None):
        return self.request.user

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(self.request, 'Your profile has been updated successfully!')
        return response
