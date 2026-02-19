from django.db import models
from django.conf import settings


class Client(models.Model):
    """Client model for managing customer information."""

    name = models.CharField(max_length=200, help_text='Client or company name')
    email = models.EmailField(blank=True, help_text='Primary contact email')
    phone = models.CharField(max_length=50, blank=True, help_text='Contact phone number')
    company = models.CharField(max_length=200, blank=True, help_text='Company name (if different from client name)')
    address = models.TextField(blank=True, help_text='Full address')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='clients_created',
        help_text='User who created this client'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True, help_text='Is this client active?')

    class Meta:
        ordering = ['name']
        verbose_name = 'Client'
        verbose_name_plural = 'Clients'

    def __str__(self):
        return self.name

    def get_active_projects_count(self):
        """Return count of active projects for this client."""
        return self.projects.filter(status='ACTIVE').count()

    def get_total_budget(self):
        """Return total budget across all active projects."""
        from django.db.models import Sum
        result = self.projects.filter(status='ACTIVE').aggregate(Sum('budget_amount'))
        return result['budget_amount__sum'] or 0
