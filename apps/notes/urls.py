from django.urls import path

from .views import note_create, note_delete, note_get, note_list, note_page, note_save

app_name = 'notes'

urlpatterns = [
    path("", note_page, name="note_page"),
    path("api/list/", note_list, name="note_list"),
    path("api/create/", note_create, name="note_create"),
    path("api/<int:note_id>/get/", note_get, name="note_get"),
    path("api/<int:note_id>/save/", note_save, name="note_save"),
    path("api/<int:note_id>/delete/", note_delete, name="note_delete"),
]
