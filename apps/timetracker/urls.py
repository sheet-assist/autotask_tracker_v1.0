from django.urls import path
from .views import (
    DashboardView, TimeEntryListView, TimeEntryDetailView,
    TimeEntryCreateView, TimeEntryUpdateView, TimeEntryDeleteView,
    TimeEntrySubmitView, TimeEntryDeactivateView, TimeEntryApprovalListView,
    TimeEntryApproveView, TimeEntryRejectView, CommentCreateView
)

app_name = 'timetracker'

urlpatterns = [
    path('', DashboardView.as_view(), name='dashboard'),

    # Time Entries
    path('entries/', TimeEntryListView.as_view(), name='timeentry_list'),
    path('entries/create/', TimeEntryCreateView.as_view(), name='timeentry_create'),
    path('entries/<int:pk>/', TimeEntryDetailView.as_view(), name='timeentry_detail'),
    path('entries/<int:pk>/edit/', TimeEntryUpdateView.as_view(), name='timeentry_update'),
    path('entries/<int:pk>/delete/', TimeEntryDeleteView.as_view(), name='timeentry_delete'),
    path('entries/<int:pk>/deactivate/', TimeEntryDeactivateView.as_view(), name='timeentry_deactivate'),
    path('entries/<int:pk>/submit/', TimeEntrySubmitView.as_view(), name='timeentry_submit'),

    # Approval
    path('approvals/', TimeEntryApprovalListView.as_view(), name='approval_list'),
    path('entries/<int:pk>/approve/', TimeEntryApproveView.as_view(), name='timeentry_approve'),
    path('entries/<int:pk>/reject/', TimeEntryRejectView.as_view(), name='timeentry_reject'),

    # Comments
    path('entries/<int:entry_pk>/comments/', CommentCreateView.as_view(), name='comment_create'),
]
