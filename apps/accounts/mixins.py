"""
Permission mixins for role-based access control.
"""
from django.contrib.auth.mixins import UserPassesTestMixin
from django.contrib import messages
from django.shortcuts import redirect


class AdminRequiredMixin(UserPassesTestMixin):
    """Mixin to require admin role for a view."""

    def test_func(self):
        return self.request.user.is_authenticated and self.request.user.is_admin

    def handle_no_permission(self):
        messages.error(self.request, 'You do not have permission to access this page. Admin access required.')
        return redirect('timetracker:dashboard')


class TeamLeadRequiredMixin(UserPassesTestMixin):
    """Mixin to require team lead or admin role for a view."""

    def test_func(self):
        return self.request.user.is_authenticated and (
            self.request.user.is_team_lead or self.request.user.is_admin
        )

    def handle_no_permission(self):
        messages.error(self.request, 'You do not have permission to access this page. Team Lead or Admin access required.')
        return redirect('timetracker:dashboard')


class AdminOrTeamLeadRequiredMixin(TeamLeadRequiredMixin):
    """Alias for TeamLeadRequiredMixin for clarity."""
    pass
