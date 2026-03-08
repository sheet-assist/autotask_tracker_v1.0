from django.contrib import admin

from .models import Note


@admin.register(Note)
class NoteAdmin(admin.ModelAdmin):
    list_display  = ("title", "user", "status", "visibility", "updated_at")
    list_filter   = ("status", "visibility")
    readonly_fields = ("updated_at",)
