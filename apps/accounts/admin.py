from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Custom admin for User model with role and hourly rate fields."""

    list_display = ['username', 'email', 'first_name', 'last_name', 'role', 'hourly_rate', 'team_lead', 'is_active']
    list_filter = ['role', 'is_active', 'is_staff', 'team_lead']
    search_fields = ['username', 'first_name', 'last_name', 'email']

    fieldsets = BaseUserAdmin.fieldsets + (
        ('Role & Billing', {
            'fields': ('role', 'hourly_rate', 'team_lead')
        }),
    )

    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('Role & Billing', {
            'fields': ('role', 'hourly_rate', 'team_lead')
        }),
    )
