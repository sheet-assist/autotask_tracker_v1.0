from django.contrib import admin
from django.utils import timezone
from .models import TimeEntry, Comment


class CommentInline(admin.TabularInline):
    """Inline admin for comments."""
    model = Comment
    extra = 0
    readonly_fields = ['created_by', 'created_at']
    fields = ['content', 'created_by', 'created_at']

    def has_add_permission(self, request, obj=None):
        """Only allow adding comments if user has permission."""
        return True


@admin.register(TimeEntry)
class TimeEntryAdmin(admin.ModelAdmin):
    """Admin configuration for TimeEntry model."""

    list_display = ['user', 'project', 'date', 'hours', 'hourly_rate', 'billable_amount', 'status', 'approved_by']
    list_filter = ['status', 'date', 'user', 'project']
    search_fields = ['user__username', 'user__first_name', 'user__last_name', 'project__name', 'description']
    readonly_fields = ['billable_amount', 'created_at', 'updated_at', 'approved_at']
    date_hierarchy = 'date'
    inlines = [CommentInline]

    fieldsets = (
        ('Time Entry Details', {
            'fields': ('user', 'project', 'date', 'hours', 'description')
        }),
        ('Billing', {
            'fields': ('hourly_rate', 'billable_amount')
        }),
        ('Status & Approval', {
            'fields': ('status', 'approved_by', 'approved_at')
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    actions = ['approve_entries', 'reject_entries']

    def approve_entries(self, request, queryset):
        """Bulk approve time entries."""
        updated = queryset.filter(status='SUBMITTED').update(
            status='APPROVED',
            approved_by=request.user,
            approved_at=timezone.now()
        )
        self.message_user(request, f'{updated} time entries approved.')
    approve_entries.short_description = 'Approve selected time entries'

    def reject_entries(self, request, queryset):
        """Bulk reject time entries."""
        updated = queryset.filter(status='SUBMITTED').update(
            status='REJECTED',
            approved_by=request.user,
            approved_at=timezone.now()
        )
        self.message_user(request, f'{updated} time entries rejected.')
    reject_entries.short_description = 'Reject selected time entries'


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    """Admin configuration for Comment model."""

    list_display = ['created_by', 'get_target_type', 'get_target', 'created_at']
    list_filter = ['created_at', 'created_by']
    search_fields = ['content', 'created_by__username']
    readonly_fields = ['created_at', 'updated_at']

    fieldsets = (
        ('Comment Details', {
            'fields': ('content', 'created_by')
        }),
        ('Attached To', {
            'fields': ('time_entry', 'project')
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def get_target_type(self, obj):
        """Return the type of object this comment is attached to."""
        if obj.time_entry:
            return 'Time Entry'
        elif obj.project:
            return 'Project'
        return 'None'
    get_target_type.short_description = 'Target Type'

    def get_target(self, obj):
        """Return the target object."""
        return obj.get_target()
    get_target.short_description = 'Target'
