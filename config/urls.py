"""
URL configuration for Autotask Tracker project.
"""
from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView
from django.conf import settings

urlpatterns = [
    path('admin/', admin.site.urls),

    # App URLs
    path('accounts/', include('apps.accounts.urls')),
    path('clients/', include('apps.clients.urls')),
    path('projects/', include('apps.projects.urls')),
    path('reports/', include('apps.reports.urls')),
    path('notes/', include('apps.notes.urls', namespace='notes')),
    path('', include('apps.timetracker.urls')),

    # Redirect root to dashboard
    path('', RedirectView.as_view(pattern_name='timetracker:dashboard', permanent=False)),
]

# Custom error handlers
handler404 = 'django.views.defaults.page_not_found'
handler500 = 'django.views.defaults.server_error'

# Serve static files in development
if settings.DEBUG:
    from django.conf.urls.static import static
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
