from django.test import TestCase, Client as TestClient
from django.urls import reverse
from datetime import date
from decimal import Decimal

from apps.accounts.models import User
from apps.clients.models import Client
from apps.projects.models import Project
from apps.timetracker.models import TimeEntry
from apps.reports.forms import TimeSummaryFilterForm, ProjectBudgetFilterForm, UserActivityFilterForm


class ReportViewTests(TestCase):
    """Test report views."""

    def setUp(self):
        self.client = TestClient()
        self.admin = User.objects.create_user(
            username='admin', password='testpass123',
            role=User.Role.ADMIN, email='admin@test.com',
            hourly_rate=Decimal('100.00')
        )
        self.team_lead = User.objects.create_user(
            username='teamlead', password='testpass123',
            role=User.Role.TEAM_LEAD, email='lead@test.com',
            hourly_rate=Decimal('75.00')
        )
        self.freelancer = User.objects.create_user(
            username='freelancer', password='testpass123',
            role=User.Role.FREELANCER, email='free@test.com',
            team_lead=self.team_lead, hourly_rate=Decimal('50.00')
        )
        self.client_obj = Client.objects.create(
            name='Test Client', created_by=self.admin
        )
        self.project = Project.objects.create(
            name='Test Project', client=self.client_obj,
            start_date=date.today(), budget_hours=Decimal('100.00'),
            budget_amount=Decimal('5000.00'), created_by=self.admin
        )
        self.project.assigned_freelancers.add(self.freelancer)

        # Create some time entries
        TimeEntry.objects.create(
            user=self.freelancer, project=self.project,
            date=date.today(), hours=Decimal('8.00'),
            hourly_rate=Decimal('50.00'), billable_amount=Decimal('400.00'),
            description='Test entry', status='APPROVED'
        )

    def test_time_summary_report_loads(self):
        """Test time summary report returns 200 for authenticated user."""
        self.client.login(username='admin', password='testpass123')
        response = self.client.get(reverse('reports:time_summary'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('entries', response.context)
        self.assertIn('total_hours', response.context)

    def test_time_summary_report_unauthenticated(self):
        """Test time summary redirects unauthenticated users."""
        response = self.client.get(reverse('reports:time_summary'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('login', response.url)

    def test_time_summary_filters_work(self):
        """Test filtering by status returns correct entries."""
        self.client.login(username='admin', password='testpass123')
        response = self.client.get(
            reverse('reports:time_summary') + '?status=APPROVED'
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_entries'], 1)

    def test_project_summary_report_loads(self):
        """Test project budget report returns 200."""
        self.client.login(username='admin', password='testpass123')
        response = self.client.get(reverse('reports:project_summary'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('projects_data', response.context)
        self.assertGreaterEqual(response.context['total_projects'], 1)

    def test_user_activity_report_loads(self):
        """Test user activity report returns 200."""
        self.client.login(username='admin', password='testpass123')
        response = self.client.get(reverse('reports:user_activity'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('users_data', response.context)

    def test_freelancer_sees_only_own_data(self):
        """Test freelancer's time summary is filtered to their entries."""
        # Create an entry for admin (different user)
        TimeEntry.objects.create(
            user=self.admin, project=self.project,
            date=date.today(), hours=Decimal('4.00'),
            hourly_rate=Decimal('100.00'), billable_amount=Decimal('400.00'),
            description='Admin entry', status='APPROVED'
        )
        self.client.login(username='freelancer', password='testpass123')
        response = self.client.get(reverse('reports:time_summary'))
        self.assertEqual(response.status_code, 200)
        # Freelancer should only see their own entry (8 hours), not admin's (4 hours)
        self.assertEqual(response.context['total_hours'], Decimal('8.00'))


class ExportViewTests(TestCase):
    """Test Excel export views."""

    def setUp(self):
        self.client = TestClient()
        self.admin = User.objects.create_user(
            username='admin', password='testpass123',
            role=User.Role.ADMIN, hourly_rate=Decimal('100.00')
        )
        self.freelancer = User.objects.create_user(
            username='freelancer', password='testpass123',
            role=User.Role.FREELANCER, hourly_rate=Decimal('50.00')
        )
        client_obj = Client.objects.create(
            name='Test Client', created_by=self.admin
        )
        self.project = Project.objects.create(
            name='Test Project', client=client_obj,
            start_date=date.today(), budget_hours=Decimal('100.00'),
            budget_amount=Decimal('5000.00'), created_by=self.admin
        )
        self.project.assigned_freelancers.add(self.freelancer)

        TimeEntry.objects.create(
            user=self.freelancer, project=self.project,
            date=date.today(), hours=Decimal('8.00'),
            hourly_rate=Decimal('50.00'), billable_amount=Decimal('400.00'),
            description='Export test entry', status='APPROVED'
        )

    def test_export_time_summary_excel(self):
        """Test time summary Excel export returns correct content type."""
        self.client.login(username='admin', password='testpass123')
        response = self.client.get(reverse('reports:export_time_summary'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response['Content-Type'],
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        self.assertIn('attachment', response['Content-Disposition'])
        self.assertIn('time_summary', response['Content-Disposition'])

    def test_export_project_summary_excel(self):
        """Test project summary Excel export works."""
        self.client.login(username='admin', password='testpass123')
        response = self.client.get(reverse('reports:export_project_summary'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response['Content-Type'],
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        self.assertIn('project_summary', response['Content-Disposition'])

    def test_export_user_activity_excel(self):
        """Test user activity Excel export works."""
        self.client.login(username='admin', password='testpass123')
        response = self.client.get(reverse('reports:export_user_activity'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response['Content-Type'],
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        )
        self.assertIn('user_activity', response['Content-Disposition'])


class ReportFilterFormTests(TestCase):
    """Test report filter forms."""

    def setUp(self):
        self.admin = User.objects.create_user(
            username='admin', password='testpass123',
            role=User.Role.ADMIN
        )
        self.team_lead = User.objects.create_user(
            username='teamlead', password='testpass123',
            role=User.Role.TEAM_LEAD
        )
        self.freelancer = User.objects.create_user(
            username='freelancer', password='testpass123',
            role=User.Role.FREELANCER, team_lead=self.team_lead
        )

    def test_time_summary_form_freelancer_restrictions(self):
        """Test freelancer's user field is restricted to themselves."""
        form = TimeSummaryFilterForm(data={}, user=self.freelancer)
        user_queryset = form.fields['user'].queryset
        self.assertEqual(user_queryset.count(), 1)
        self.assertEqual(user_queryset.first(), self.freelancer)

    def test_time_summary_form_admin_full_access(self):
        """Test admin sees all users in the form."""
        form = TimeSummaryFilterForm(data={}, user=self.admin)
        user_queryset = form.fields['user'].queryset
        # Admin sees all active users
        self.assertEqual(user_queryset.count(), User.objects.filter(is_active=True).count())

    def test_time_summary_form_status_choices(self):
        """Test status dropdown is populated with TimeEntry status choices."""
        form = TimeSummaryFilterForm(data={}, user=self.admin)
        status_choices = form.fields['status'].choices
        # First choice should be "All Status"
        self.assertEqual(status_choices[0][0], '')
        # Should have more than just the default
        self.assertGreater(len(status_choices), 1)

    def test_user_activity_form_teamlead_sees_team(self):
        """Test team lead sees their team in user activity form."""
        form = UserActivityFilterForm(data={}, user=self.team_lead)
        user_queryset = form.fields['user'].queryset
        # Team lead sees themselves + their team members
        self.assertIn(self.team_lead, user_queryset)
        self.assertIn(self.freelancer, user_queryset)
