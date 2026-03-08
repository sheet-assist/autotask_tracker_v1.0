from django.conf import settings
from django.db import models
from django.utils import timezone


class Note(models.Model):

    class Visibility(models.TextChoices):
        PRIVATE = 'private', 'Private'
        PUBLIC  = 'public',  'Public'

    class Status(models.TextChoices):
        PENDING   = 'pending',   'Pending'
        WORKING   = 'working',   'Working'
        COMPLETED = 'completed', 'Completed'

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notes",
    )
    title      = models.CharField(max_length=200, default="Untitled")
    content    = models.TextField(blank=True, default="")
    visibility = models.CharField(
        max_length=10,
        choices=Visibility.choices,
        default=Visibility.PRIVATE,
    )
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.PENDING,
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='notes_last_updated',
    )
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return f"{self.title} ({self.user.username}) [{self.visibility}]"


class Suggestion(models.Model):

    class Status(models.TextChoices):
        PENDING  = 'pending',  'Pending'
        ACCEPTED = 'accepted', 'Accepted'
        APPLIED  = 'applied',  'Applied'
        REJECTED = 'rejected', 'Rejected'

    user       = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='suggestions',
    )
    title      = models.CharField(max_length=200)
    body       = models.TextField(blank=True)
    status     = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.PENDING,
    )
    admin_note = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} ({self.user.username}) [{self.status}]"
