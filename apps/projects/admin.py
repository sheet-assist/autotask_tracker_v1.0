from django.contrib import admin
from .models import Project, ProjectAssignment


class ProjectAssignmentInline(admin.TabularInline):
    model = ProjectAssignment
    extra = 0


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    """Admin configuration for Project model."""

    list_display = ['name', 'client', 'status', 'start_date', 'end_date', 'budget_hours', 'budget_amount', 'hourly_rate', 'created_by']
    list_filter = ['status', 'start_date', 'client']
    search_fields = ['name', 'client__name', 'description']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [ProjectAssignmentInline]
    date_hierarchy = 'start_date'

    fieldsets = (
        ('Project Information', {
            'fields': ('name', 'client', 'description', 'status')
        }),
        ('Schedule', {
            'fields': ('start_date', 'end_date')
        }),
        ('Budget', {
            'fields': ('budget_hours', 'budget_amount', 'hourly_rate')
        }),
        ('Team Assignment', {
            'fields': ()
        }),
        ('Metadata', {
            'fields': ('created_by', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def save_model(self, request, obj, form, change):
        """Automatically set created_by on creation."""
        if not change:  # Only on creation
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
