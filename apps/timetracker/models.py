from django.db import models
from django.conf import settings
from apps.projects.models import Project


class TimeEntryManager(models.Manager):
    """Custom manager for TimeEntry model."""

    def active(self):
        """Return only active time entries."""
        return self.filter(is_active=True)

    def pending_approval(self):
        """Return time entries pending approval."""
        return self.filter(status='SUBMITTED', is_active=True)

    def for_user(self, user):
        """Return time entries for a specific user."""
        return self.filter(user=user, is_active=True)

    def approved(self):
        """Return approved time entries."""
        return self.filter(status='APPROVED', is_active=True)


class TimeEntry(models.Model):
    """Time entry model for tracking work hours and billing."""

    class Status(models.TextChoices):
        DRAFT = 'DRAFT', 'Draft'
        SUBMITTED = 'SUBMITTED', 'Submitted'
        APPROVED = 'APPROVED', 'Approved'
        REJECTED = 'REJECTED', 'Rejected'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='time_entries',
        help_text='Freelancer who logged this time'
    )
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='time_entries',
        help_text='Project for this time entry'
    )
    date = models.DateField(help_text='Date of work performed')
    start_time = models.TimeField(
        null=True,
        blank=True,
        help_text='Start time of work (optional)'
    )
    end_time = models.TimeField(
        null=True,
        blank=True,
        help_text='End time of work (optional)'
    )
    hours = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        help_text='Hours worked (auto-calculated from start/end time if provided)'
    )
    description = models.TextField(help_text='Description of work performed')
    hourly_rate = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        help_text='Hourly rate snapshot at time of entry (USD)'
    )
    billable_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        help_text='Calculated billable amount (hours × rate)',
        null=True,
        blank=True
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        help_text='Current entry status'
    )
    is_active = models.BooleanField(
        default=True,
        help_text='Soft delete flag for time entries'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='time_entries_approved',
        help_text='User who approved this entry'
    )
    approved_at = models.DateTimeField(null=True, blank=True, help_text='When was this entry approved')

    objects = TimeEntryManager()

    class Meta:
        ordering = ['-date', '-created_at']
        verbose_name = 'Time Entry'
        verbose_name_plural = 'Time Entries'

    def __str__(self):
        return f"{self.user.get_full_name_or_username()} - {self.project.name} - {self.date} ({self.hours}h)"

    def save(self, *args, **kwargs):
        """Override save to calculate hours from time range and billable amount."""
        # Calculate hours from start_time and end_time if provided
        if self.start_time and self.end_time:
            from datetime import datetime, timedelta
            from decimal import Decimal
            # Combine date with times to create datetime objects
            start_dt = datetime.combine(self.date, self.start_time)
            end_dt = datetime.combine(self.date, self.end_time)

            # Handle case where end time is before start time (crosses midnight)
            if end_dt < start_dt:
                end_dt += timedelta(days=1)

            # Calculate duration in hours (convert to Decimal for proper calculation)
            duration = end_dt - start_dt
            self.hours = Decimal(str(duration.total_seconds() / 3600))

        # Set hourly rate from user if not provided
        if not self.hourly_rate and self.user:
            self.hourly_rate = self.user.hourly_rate

        # Calculate billable amount if not set
        if self.hourly_rate and self.hours:
            self.billable_amount = self.hours * self.hourly_rate

        super().save(*args, **kwargs)

    def can_edit(self, user):
        """Check if a user can edit this time entry."""
        if user.is_admin:
            return True
        return self.user == user and self.status != self.Status.APPROVED

    def can_delete(self, user):
        """Check if a user can delete this time entry."""
        # Only owner can delete draft entries
        return self.status == self.Status.DRAFT and self.user == user

    def get_time_display(self):
        """Get formatted time range or hours display."""
        if self.start_time and self.end_time:
            return f"{self.start_time.strftime('%I:%M %p')} - {self.end_time.strftime('%I:%M %p')}"
        return f"{self.hours}h"


class Comment(models.Model):
    """Comment model for feedback on time entries and projects."""

    content = models.TextField(help_text='Comment text')
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='comments',
        help_text='User who created this comment'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Polymorphic relationships - comment can be on time entry OR project
    time_entry = models.ForeignKey(
        TimeEntry,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='comments',
        help_text='Time entry this comment is attached to'
    )
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='comments',
        help_text='Project this comment is attached to'
    )

    class Meta:
        ordering = ['created_at']
        verbose_name = 'Comment'
        verbose_name_plural = 'Comments'

    def __str__(self):
        target = self.time_entry or self.project
        return f"Comment by {self.created_by.get_full_name_or_username()} on {target}"

    def get_target(self):
        """Return the object this comment is attached to."""
        return self.time_entry or self.project
