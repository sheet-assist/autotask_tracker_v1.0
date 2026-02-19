"""
Permission decorators for role-based access control.
"""
from functools import wraps
from django.contrib import messages
from django.shortcuts import redirect


def admin_required(view_func):
    """
    Decorator to require admin role for a view.
    Usage: @admin_required
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.error(request, 'You must be logged in to access this page.')
            return redirect('accounts:login')

        if not request.user.is_admin:
            messages.error(request, 'You do not have permission to access this page. Admin access required.')
            return redirect('timetracker:dashboard')

        return view_func(request, *args, **kwargs)
    return wrapper


def team_lead_required(view_func):
    """
    Decorator to require team lead or admin role for a view.
    Usage: @team_lead_required
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.error(request, 'You must be logged in to access this page.')
            return redirect('accounts:login')

        if not (request.user.is_team_lead or request.user.is_admin):
            messages.error(request, 'You do not have permission to access this page. Team Lead or Admin access required.')
            return redirect('timetracker:dashboard')

        return view_func(request, *args, **kwargs)
    return wrapper


def freelancer_or_above_required(view_func):
    """
    Decorator to require any authenticated user (freelancer, team lead, or admin).
    Usage: @freelancer_or_above_required

    This is essentially the same as @login_required but kept for semantic consistency.
    """
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.error(request, 'You must be logged in to access this page.')
            return redirect('accounts:login')

        return view_func(request, *args, **kwargs)
    return wrapper
