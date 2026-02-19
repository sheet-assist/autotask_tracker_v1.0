from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Custom User model with role-based access and hourly rate tracking."""

    class Role(models.TextChoices):
        ADMIN = 'ADMIN', 'Admin'
        TEAM_LEAD = 'TEAM_LEAD', 'Team Lead'
        FREELANCER = 'FREELANCER', 'Freelancer'

    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.FREELANCER,
        help_text='User role determines access permissions'
    )
    hourly_rate = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0.00,
        help_text='Default hourly rate for billing (USD)'
    )
    team_lead = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='team_members',
        limit_choices_to={'role__in': [Role.TEAM_LEAD, Role.ADMIN]},
        help_text='Team lead for this freelancer (if applicable)'
    )

    class Meta:
        ordering = ['first_name', 'last_name', 'username']

    def __str__(self):
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name} ({self.get_role_display()})"
        return f"{self.username} ({self.get_role_display()})"

    @property
    def is_admin(self):
        """Check if user is an admin."""
        return self.role == self.Role.ADMIN

    @property
    def is_team_lead(self):
        """Check if user is a team lead."""
        return self.role == self.Role.TEAM_LEAD

    @property
    def is_freelancer(self):
        """Check if user is a freelancer."""
        return self.role == self.Role.FREELANCER

    def get_full_name_or_username(self):
        """Return full name if available, otherwise username."""
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}"
        return self.username
