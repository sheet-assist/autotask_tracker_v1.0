from django.urls import path
from . import views

app_name = 'reports'

urlpatterns = [
    # Report views
    path('time-summary/', views.TimeSummaryReportView.as_view(), name='time_summary'),
    path('project-summary/', views.ProjectBudgetReportView.as_view(), name='project_summary'),
    path('user-activity/', views.UserActivityReportView.as_view(), name='user_activity'),
    path('billing-summary/', views.BillingSummaryReportView.as_view(), name='billing_summary'),

    # Export views
    path('export/time-summary/', views.ExportTimeSummaryView.as_view(), name='export_time_summary'),
    path('export/project-summary/', views.ExportProjectSummaryView.as_view(), name='export_project_summary'),
    path('export/user-activity/', views.ExportUserActivityView.as_view(), name='export_user_activity'),
]
