from django.urls import path
from .views import (
    ProjectListView, ProjectDetailView, ProjectCreateView,
    ProjectUpdateView, ProjectWorkStatusUpdateView, ProjectBillingListView, ProjectBillingExportView
)

app_name = 'projects'

urlpatterns = [
    path('', ProjectListView.as_view(), name='project_list'),
    path('create/', ProjectCreateView.as_view(), name='project_create'),
    path('<int:pk>/', ProjectDetailView.as_view(), name='project_detail'),
    path('<int:pk>/edit/', ProjectUpdateView.as_view(), name='project_update'),
    path('<int:pk>/update-status/', ProjectWorkStatusUpdateView.as_view(), name='project_update_status'),
    path('billing/', ProjectBillingListView.as_view(), name='project_billing'),
    path('billing/export/', ProjectBillingExportView.as_view(), name='project_billing_export'),
]
