import json
import re

from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import Note

_META_RE = re.compile(r'\{@([wdpa]):(\d+)\}')


@login_required
def note_page(request):
    return render(request, "notes/editor.html")


@login_required
def note_list(request):
    # Own notes + all public notes (no duplicates)
    notes = list(
        Note.objects.filter(
            Q(user=request.user) | Q(visibility=Note.Visibility.PUBLIC)
        ).distinct().values(
            "id", "title", "content", "created_at", "updated_at", "visibility", "status", "user_id",
            "updated_by__first_name", "updated_by__last_name", "updated_by__username",
        )
    )
    now_ms = int(timezone.now().timestamp() * 1000)
    for n in notes:
        # Compute total duration from embedded metadata
        total_ms = 0
        content = n.pop("content", "") or ""
        for line in content.split("\n"):
            markers = {m[0]: int(m[1]) for m in _META_RE.findall(line)}
            w = markers.get("w") or markers.get("p")  # legacy p
            d = markers.get("d")
            a = markers.get("a", 0)
            if d and w:
                total_ms += a + (d - w)
            elif w and not d:
                total_ms += a + (now_ms - w)
            elif a:
                total_ms += a
        n["total_duration_ms"] = total_ms
        n["created_at"] = n["created_at"].isoformat()
        n["updated_at"] = n["updated_at"].isoformat()
        n["is_owner"]   = (n["user_id"] == request.user.id)
        del n["user_id"]
        first    = n.pop("updated_by__first_name") or ""
        last     = n.pop("updated_by__last_name") or ""
        username = n.pop("updated_by__username") or ""
        full_name = f"{first} {last}".strip()
        n["updated_by_name"] = full_name or username or None
    return JsonResponse({"notes": notes})


@login_required
def note_get(request, note_id):
    # Admins can read any note; others can read own notes or public notes
    if request.user.is_admin:
        note = get_object_or_404(Note, id=note_id)
    else:
        note = get_object_or_404(
            Note,
            Q(id=note_id) & (Q(user=request.user) | Q(visibility=Note.Visibility.PUBLIC))
        )
    updated_by_name = None
    if note.updated_by:
        updated_by_name = note.updated_by.get_full_name() or note.updated_by.username
    return JsonResponse({
        "id":              note.id,
        "title":           note.title,
        "content":         note.content,
        "created_at":      note.created_at.isoformat(),
        "updated_at":      note.updated_at.isoformat(),
        "username":        note.user.get_full_name() or note.user.username,
        "updated_by_name": updated_by_name,
        "visibility":      note.visibility,
        "status":          note.status,
        "is_owner":        (note.user_id == request.user.id),
    })


@login_required
@require_POST
def note_create(request):
    note = Note.objects.create(user=request.user, title="Untitled", content="", updated_by=request.user)
    return JsonResponse({
        "id":         note.id,
        "title":      note.title,
        "created_at": note.created_at.isoformat(),
        "updated_at": note.updated_at.isoformat(),
    })


@login_required
@require_POST
def note_delete(request, note_id):
    # Only the owner can delete their own note
    note = get_object_or_404(Note, id=note_id, user=request.user)
    note.delete()
    return JsonResponse({"ok": True})


@login_required
@require_POST
def note_save(request, note_id):
    # Only the owner can save/edit a note
    note = get_object_or_404(Note, id=note_id, user=request.user)
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"ok": False, "error": "bad payload"}, status=400)
    if "title" in data:
        note.title = data["title"] or "Untitled"
    if "content" in data:
        note.content = data["content"]
    if "visibility" in data and data["visibility"] in Note.Visibility.values:
        note.visibility = data["visibility"]
    if "status" in data and data["status"] in Note.Status.values:
        note.status = data["status"]
    note.updated_by = request.user
    note.save()
    return JsonResponse({
        "ok":              True,
        "visibility":      note.visibility,
        "status":          note.status,
        "updated_at":      note.updated_at.isoformat(),
        "updated_by_name": note.updated_by.get_full_name() or note.updated_by.username,
    })
