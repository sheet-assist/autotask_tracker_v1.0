from django.db import models
from django.conf import settings
from django.utils import timezone
from django.utils.functional import cached_property
from datetime import timedelta
from apps.clients.models import Client


class ProjectManager(models.Manager):
    """Custom manager for Project model."""

    def active(self):
        """Return only active projects."""
        return self.filter(status='ACTIVE')

    def for_user(self, user):
        """Return projects assigned to a user."""
        return self.filter(assigned_freelancers=user)


class Project(models.Model):
    """Project model for managing client projects with budget tracking."""

    class Status(models.TextChoices):
        ACTIVE = 'ACTIVE', 'Active'
        ON_HOLD = 'ON_HOLD', 'On Hold'
        COMPLETED = 'COMPLETED', 'Completed'
        CANCELLED = 'CANCELLED', 'Cancelled'

    class WorkStatus(models.TextChoices):
        PENDING = 'PENDING', 'Pending'
        WORKING = 'WORKING', 'Working'
        REVIEW = 'REVIEW', 'In Review'
        CLIENT_PENDING = 'CLIENT_PENDING', 'Client Pending'
        LEAD_PENDING = 'LEAD_PENDING', 'Lead Pending'
        DONE = 'DONE', 'Done'
        BLOCKED = 'BLOCKED', 'Blocked'

    class Priority(models.TextChoices):
        NORMAL = 'NORMAL', 'Normal'
        MODERATE = 'MODERATE', 'Moderate'
        URGENT = 'URGENT', 'Urgent'
        ESCALATED = 'ESCALATED', 'Escalated'

    class Source(models.TextChoices):
        DIRECT = 'DIRECT', 'Direct'
        UPWORK = 'UPWORK', 'Upwork'
        OTHER = 'OTHER', 'Other'

    name = models.CharField(max_length=200, help_text='Project name')
    client = models.ForeignKey(
        Client,
        on_delete=models.CASCADE,
        related_name='projects',
        help_text='Client for this project'
    )
    description = models.TextField(blank=True, help_text='Project description and details')
    start_date = models.DateField(help_text='Project start date')
    end_date = models.DateField(null=True, blank=True, help_text='Project end date (optional)')
    due_date = models.DateField(null=True, blank=True, help_text='Delivery due date')
    priority = models.CharField(
        max_length=20,
        choices=Priority.choices,
        default=Priority.NORMAL,
        help_text='Project priority'
    )
    project_source = models.CharField(
        max_length=20,
        choices=Source.choices,
        default=Source.DIRECT,
        help_text='Where this project originated'
    )
    budget_hours = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0.00,
        help_text='Total hours budgeted for this project'
    )
    budget_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0.00,
        help_text='Total budget amount in USD'
    )
    hourly_rate = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        null=True,
        blank=True,
        help_text='Project hourly rate override (USD)'
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
        help_text='Current project status'
    )
    work_status = models.CharField(
        max_length=20,
        choices=WorkStatus.choices,
        default=WorkStatus.PENDING,
        help_text='Current work status'
    )
    docs_folder = models.CharField(
        max_length=500,
        blank=True,
        help_text='OneDrive path for project documents'
    )
    delivery_folder = models.CharField(
        max_length=500,
        blank=True,
        help_text='OneDrive path for deliverables'
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='projects_created',
        help_text='User who created this project'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    assigned_freelancers = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='assigned_projects',
        through='ProjectAssignment',
        blank=True,
        help_text='Freelancers assigned to this project'
    )

    objects = ProjectManager()

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Project'
        verbose_name_plural = 'Projects'

    def __str__(self):
        return f"{self.name} - {self.client.name}"

    def get_hours_used(self):
        """Calculate total hours used from approved time entries."""
        from django.db.models import Sum
        result = self.time_entries.filter(status='APPROVED', is_active=True).aggregate(Sum('hours'))
        return result['hours__sum'] or 0

    def get_hours_remaining(self):
        """Calculate remaining hours in budget."""
        return self.budget_hours - self.get_hours_used()

    def get_budget_used(self):
        """Calculate total budget amount used from approved time entries."""
        if self.hourly_rate is not None:
            return self.get_hours_used() * self.hourly_rate

        from django.db.models import Sum
        result = self.time_entries.filter(status='APPROVED', is_active=True).aggregate(Sum('billable_amount'))
        return result['billable_amount__sum'] or 0

    def get_budget_remaining(self):
        """Calculate remaining budget amount."""
        return self.budget_amount - self.get_budget_used()

    def get_budget_percentage(self):
        """Calculate percentage of budget used."""
        if self.budget_amount > 0:
            return (self.get_budget_used() / self.budget_amount) * 100
        return 0

    def is_over_budget(self):
        """Check if project is over budget."""
        return self.get_budget_used() > self.budget_amount

    def get_due_status_label(self):
        """Return due date status label based on proximity to today."""
        if not self.due_date:
            return None
        today = timezone.localdate()
        if self.due_date < today:
            return 'Escalated'
        if self.due_date == today:
            return 'Urgent'
        if self.due_date == today + timedelta(days=1):
            return 'Moderate'
        return 'Normal'

    def get_due_status_class(self):
        """Return Bootstrap class for due date status."""
        if not self.due_date:
            return None
        today = timezone.localdate()
        if self.due_date < today:
            return 'danger'
        if self.due_date == today:
            return 'warning'
        if self.due_date == today + timedelta(days=1):
            return 'info'
        return 'success'

    @cached_property
    def primary_freelancer(self):
        """Return the primary freelancer assigned to this project, if any."""
        assignment = self.assignments.select_related('freelancer').filter(is_primary=True).first()
        return assignment.freelancer if assignment else None


class ProjectAssignment(models.Model):
    """Assignment of a freelancer to a project with primary flag."""

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='assignments'
    )
    freelancer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='project_assignments'
    )
    is_primary = models.BooleanField(default=False)

    class Meta:
        unique_together = ('project', 'freelancer')
        verbose_name = 'Project Assignment'
        verbose_name_plural = 'Project Assignments'

    def __str__(self):
        return f"{self.project.name} - {self.freelancer.get_full_name_or_username()}"
