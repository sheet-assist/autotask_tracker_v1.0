from django.test import TestCase, Client as TestClient
from django.urls import reverse
from django.utils import timezone
from datetime import date, time, timedelta
from decimal import Decimal

from apps.accounts.models import User
from apps.clients.models import Client
from apps.projects.models import Project
from apps.timetracker.models import TimeEntry, Comment


class TimeEntryModelTests(TestCase):
    """Test TimeEntry model functionality."""

    def setUp(self):
        """Set up test data."""
        # Create users
        self.admin = User.objects.create_user(
            username='admin',
            email='admin@test.com',
            password='testpass123',
            role=User.Role.ADMIN,
            hourly_rate=Decimal('100.00')
        )
        self.freelancer = User.objects.create_user(
            username='freelancer',
            email='freelancer@test.com',
            password='testpass123',
            role=User.Role.FREELANCER,
            hourly_rate=Decimal('50.00')
        )

        # Create client and project
        self.client_obj = Client.objects.create(
            name='Test Client',
            email='client@test.com',
            created_by=self.admin
        )
        self.project = Project.objects.create(
            name='Test Project',
            client=self.client_obj,
            start_date=date.today(),
            budget_hours=Decimal('100.00'),
            budget_amount=Decimal('5000.00'),
            created_by=self.admin
        )
        self.project.assigned_freelancers.add(self.freelancer)

    def test_time_entry_creation_with_hours(self):
        """Test creating time entry with manual hours."""
        entry = TimeEntry.objects.create(
            user=self.freelancer,
            project=self.project,
            date=date.today(),
            hours=Decimal('8.00'),
            description='Test work',
            hourly_rate=self.freelancer.hourly_rate
        )

        self.assertEqual(entry.hours, Decimal('8.00'))
        self.assertEqual(entry.billable_amount, Decimal('400.00'))
        self.assertEqual(entry.status, TimeEntry.Status.DRAFT)

    def test_time_entry_auto_calculate_hours_from_time_range(self):
        """Test automatic hours calculation from start/end time."""
        entry = TimeEntry.objects.create(
            user=self.freelancer,
            project=self.project,
            date=date.today(),
            start_time=time(9, 0),  # 9:00 AM
            end_time=time(17, 0),   # 5:00 PM
            description='Test work'
        )

        self.assertEqual(entry.hours, Decimal('8.00'))
        self.assertEqual(entry.billable_amount, Decimal('400.00'))

    def test_time_entry_overnight_shift(self):
        """Test overnight shift calculation."""
        entry = TimeEntry.objects.create(
            user=self.freelancer,
            project=self.project,
            date=date.today(),
            start_time=time(22, 0),  # 10:00 PM
            end_time=time(6, 0),     # 6:00 AM (next day)
            description='Overnight work'
        )

        # Should be 8 hours (22:00 to 06:00 next day)
        self.assertEqual(entry.hours, Decimal('8.00'))

    def test_time_entry_with_minutes(self):
        """Test time entry with minutes."""
        entry = TimeEntry.objects.create(
            user=self.freelancer,
            project=self.project,
            date=date.today(),
            start_time=time(9, 15),  # 9:15 AM
            end_time=time(17, 45),   # 5:45 PM
            description='Test work with minutes'
        )

        # Should be 8.5 hours (8 hours 30 minutes)
        self.assertEqual(entry.hours, Decimal('8.50'))

    def test_time_entry_status_workflow(self):
        """Test time entry status transitions."""
        entry = TimeEntry.objects.create(
            user=self.freelancer,
            project=self.project,
            date=date.today(),
            hours=Decimal('5.00'),
            description='Test work'
        )

        # Initial status
        self.assertEqual(entry.status, TimeEntry.Status.DRAFT)

        # Submit for approval
        entry.status = TimeEntry.Status.SUBMITTED
        entry.save()
        self.assertEqual(entry.status, TimeEntry.Status.SUBMITTED)

        # Approve
        entry.status = TimeEntry.Status.APPROVED
        entry.approved_by = self.admin
        entry.approved_at = timezone.now()
        entry.save()
        self.assertEqual(entry.status, TimeEntry.Status.APPROVED)
        self.assertIsNotNone(entry.approved_by)
        self.assertIsNotNone(entry.approved_at)

    def test_can_edit_draft_entry(self):
        """Test that users can edit their own draft entries."""
        entry = TimeEntry.objects.create(
            user=self.freelancer,
            project=self.project,
            date=date.today(),
            hours=Decimal('5.00'),
            description='Test work'
        )

        self.assertTrue(entry.can_edit(self.freelancer))
        self.assertTrue(entry.can_edit(self.admin))  # Admin can edit any entry

    def test_cannot_edit_approved_entry(self):
        """Test that approved entries cannot be edited by the owner."""
        entry = TimeEntry.objects.create(
            user=self.freelancer,
            project=self.project,
            date=date.today(),
            hours=Decimal('5.00'),
            description='Test work',
            status=TimeEntry.Status.APPROVED
        )

        self.assertFalse(entry.can_edit(self.freelancer))

    def test_get_time_display(self):
        """Test get_time_display method."""
        # Entry with time range
        entry1 = TimeEntry.objects.create(
            user=self.freelancer,
            project=self.project,
            date=date.today(),
            start_time=time(9, 0),
            end_time=time(17, 0),
            description='Test'
        )
        self.assertIn('AM', entry1.get_time_display())
        self.assertIn('PM', entry1.get_time_display())

        # Entry with manual hours
        entry2 = TimeEntry.objects.create(
            user=self.freelancer,
            project=self.project,
            date=date.today(),
            hours=Decimal('8.00'),
            description='Test'
        )
        self.assertIn('8.00h', entry2.get_time_display())


class TimeEntryViewTests(TestCase):
    """Test TimeEntry views."""

    def setUp(self):
        """Set up test data."""
        self.client = TestClient()

        # Create users
        self.admin = User.objects.create_user(
            username='admin',
            email='admin@test.com',
            password='testpass123',
            role=User.Role.ADMIN,
            hourly_rate=Decimal('100.00')
        )
        self.team_lead = User.objects.create_user(
            username='teamlead',
            email='teamlead@test.com',
            password='testpass123',
            role=User.Role.TEAM_LEAD,
            hourly_rate=Decimal('75.00')
        )
        self.freelancer = User.objects.create_user(
            username='freelancer',
            email='freelancer@test.com',
            password='testpass123',
            role=User.Role.FREELANCER,
            team_lead=self.team_lead,
            hourly_rate=Decimal('50.00')
        )

        # Create client and project
        client_obj = Client.objects.create(
            name='Test Client',
            email='client@test.com',
            created_by=self.admin
        )
        self.project = Project.objects.create(
            name='Test Project',
            client=client_obj,
            start_date=date.today(),
            budget_hours=Decimal('100.00'),
            budget_amount=Decimal('5000.00'),
            created_by=self.admin
        )
        self.project.assigned_freelancers.add(self.freelancer)

    def test_dashboard_view_admin(self):
        """Test dashboard view for admin shows team workload."""
        self.client.login(username='admin', password='testpass123')
        response = self.client.get(reverse('timetracker:dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertIn('team_workload', response.context)
        self.assertIn('active_projects', response.context)

    def test_dashboard_view_freelancer(self):
        """Test dashboard view for freelancer."""
        self.client.login(username='freelancer', password='testpass123')
        response = self.client.get(reverse('timetracker:dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertIn('my_draft_entries', response.context)
        self.assertIn('my_pending_entries', response.context)

    def test_create_time_entry_with_time_range(self):
        """Test creating time entry via form with time range."""
        self.client.login(username='freelancer', password='testpass123')

        data = {
            'project': self.project.id,
            'date': date.today().isoformat(),
            'start_time': '09:00',
            'end_time': '17:00',
            'description': 'Test work'
        }

        response = self.client.post(reverse('timetracker:timeentry_create'), data)

        # Should redirect on success
        self.assertEqual(response.status_code, 302)

        # Check entry was created
        entry = TimeEntry.objects.get(description='Test work')
        self.assertEqual(entry.hours, Decimal('8.00'))
        self.assertEqual(entry.user, self.freelancer)

    def test_create_time_entry_with_manual_hours(self):
        """Test creating time entry with manual hours."""
        self.client.login(username='freelancer', password='testpass123')

        data = {
            'project': self.project.id,
            'date': date.today().isoformat(),
            'hours': '6.5',
            'description': 'Manual hours work'
        }

        response = self.client.post(reverse('timetracker:timeentry_create'), data)

        self.assertEqual(response.status_code, 302)
        entry = TimeEntry.objects.get(description='Manual hours work')
        self.assertEqual(entry.hours, Decimal('6.50'))

    def test_time_entry_list_user_filter(self):
        """Test filtering time entries by user (admin only)."""
        # Create some entries
        TimeEntry.objects.create(
            user=self.freelancer,
            project=self.project,
            date=date.today(),
            hours=Decimal('8.00'),
            description='Freelancer work'
        )

        # Admin can filter by user
        self.client.login(username='admin', password='testpass123')
        response = self.client.get(
            reverse('timetracker:timeentry_list') + f'?user={self.freelancer.id}'
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn('filtered_user', response.context)
        self.assertEqual(response.context['filtered_user'], self.freelancer)

    def test_submit_time_entry(self):
        """Test submitting a draft time entry."""
        entry = TimeEntry.objects.create(
            user=self.freelancer,
            project=self.project,
            date=date.today(),
            hours=Decimal('8.00'),
            description='Test work'
        )

        self.client.login(username='freelancer', password='testpass123')
        response = self.client.post(
            reverse('timetracker:timeentry_submit', args=[entry.pk])
        )

        self.assertEqual(response.status_code, 302)
        entry.refresh_from_db()
        self.assertEqual(entry.status, TimeEntry.Status.SUBMITTED)

    def test_approve_time_entry(self):
        """Test approving a submitted time entry."""
        entry = TimeEntry.objects.create(
            user=self.freelancer,
            project=self.project,
            date=date.today(),
            hours=Decimal('8.00'),
            description='Test work',
            status=TimeEntry.Status.SUBMITTED
        )

        self.client.login(username='teamlead', password='testpass123')
        response = self.client.post(
            reverse('timetracker:timeentry_approve', args=[entry.pk])
        )

        self.assertEqual(response.status_code, 302)
        entry.refresh_from_db()
        self.assertEqual(entry.status, TimeEntry.Status.APPROVED)
        self.assertEqual(entry.approved_by, self.team_lead)
        self.assertIsNotNone(entry.approved_at)


class ProjectWorkStatusTests(TestCase):
    """Test project work status functionality."""

    def setUp(self):
        """Set up test data."""
        self.client = TestClient()

        self.admin = User.objects.create_user(
            username='admin',
            password='testpass123',
            role=User.Role.ADMIN
        )
        self.freelancer = User.objects.create_user(
            username='freelancer',
            password='testpass123',
            role=User.Role.FREELANCER
        )

        client_obj = Client.objects.create(
            name='Test Client',
            email='client@test.com',
            created_by=self.admin
        )
        self.project = Project.objects.create(
            name='Test Project',
            client=client_obj,
            start_date=date.today(),
            budget_hours=Decimal('100.00'),
            budget_amount=Decimal('5000.00'),
            created_by=self.admin,
            work_status=Project.WorkStatus.PENDING
        )
        self.project.assigned_freelancers.add(self.freelancer)

    def test_update_work_status_by_admin(self):
        """Test admin can update project work status."""
        self.client.login(username='admin', password='testpass123')

        response = self.client.post(
            reverse('projects:project_update_status', args=[self.project.pk]),
            {'work_status': Project.WorkStatus.WORKING}
        )

        self.assertEqual(response.status_code, 302)
        self.project.refresh_from_db()
        self.assertEqual(self.project.work_status, Project.WorkStatus.WORKING)

    def test_update_work_status_by_assigned_freelancer(self):
        """Test assigned freelancer can update work status."""
        self.client.login(username='freelancer', password='testpass123')

        response = self.client.post(
            reverse('projects:project_update_status', args=[self.project.pk]),
            {'work_status': Project.WorkStatus.WORKING}
        )

        self.assertEqual(response.status_code, 302)
        self.project.refresh_from_db()
        self.assertEqual(self.project.work_status, Project.WorkStatus.WORKING)

    def test_work_status_in_team_workload(self):
        """Test work status filtering in team workload."""
        # Set project to DONE
        self.project.work_status = Project.WorkStatus.DONE
        self.project.save()

        self.client.login(username='admin', password='testpass123')
        response = self.client.get(reverse('timetracker:dashboard'))

        # Freelancer should not appear in team workload since project is DONE
        team_workload = response.context.get('team_workload', [])
        user_ids = [user.id for user in team_workload]
        self.assertNotIn(self.freelancer.id, user_ids)


class CommentTests(TestCase):
    """Test comment functionality."""

    def setUp(self):
        """Set up test data."""
        self.client = TestClient()

        self.admin = User.objects.create_user(
            username='admin',
            password='testpass123',
            role=User.Role.ADMIN,
            hourly_rate=Decimal('100.00')
        )
        self.freelancer = User.objects.create_user(
            username='freelancer',
            password='testpass123',
            role=User.Role.FREELANCER,
            hourly_rate=Decimal('50.00')
        )

        client_obj = Client.objects.create(
            name='Test Client',
            created_by=self.admin
        )
        project = Project.objects.create(
            name='Test Project',
            client=client_obj,
            start_date=date.today(),
            created_by=self.admin
        )

        self.time_entry = TimeEntry.objects.create(
            user=self.freelancer,
            project=project,
            date=date.today(),
            hours=Decimal('8.00'),
            description='Test work'
        )

    def test_add_comment_to_time_entry(self):
        """Test adding comment to time entry."""
        self.client.login(username='admin', password='testpass123')

        response = self.client.post(
            reverse('timetracker:comment_create', args=[self.time_entry.pk]),
            {'content': 'Great work!'}
        )

        self.assertEqual(response.status_code, 302)

        comment = Comment.objects.get(content='Great work!')
        self.assertEqual(comment.time_entry, self.time_entry)
        self.assertEqual(comment.created_by, self.admin)


class TimeEntryRejectTests(TestCase):
    """Test time entry rejection workflow."""

    def setUp(self):
        self.client = TestClient()
        self.admin = User.objects.create_user(
            username='admin', password='testpass123',
            role=User.Role.ADMIN, hourly_rate=Decimal('100.00')
        )
        self.team_lead = User.objects.create_user(
            username='teamlead', password='testpass123',
            role=User.Role.TEAM_LEAD, hourly_rate=Decimal('75.00')
        )
        self.freelancer = User.objects.create_user(
            username='freelancer', password='testpass123',
            role=User.Role.FREELANCER, team_lead=self.team_lead,
            hourly_rate=Decimal('50.00')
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

    def test_reject_time_entry_by_team_lead(self):
        """Test team lead can reject a submitted time entry."""
        entry = TimeEntry.objects.create(
            user=self.freelancer, project=self.project,
            date=date.today(), hours=Decimal('8.00'),
            description='Work to reject', status=TimeEntry.Status.SUBMITTED
        )
        self.client.login(username='teamlead', password='testpass123')
        response = self.client.post(
            reverse('timetracker:timeentry_reject', args=[entry.pk])
        )
        self.assertEqual(response.status_code, 302)
        entry.refresh_from_db()
        self.assertEqual(entry.status, TimeEntry.Status.REJECTED)
        self.assertEqual(entry.approved_by, self.team_lead)
        self.assertIsNotNone(entry.approved_at)

    def test_reject_time_entry_by_admin(self):
        """Test admin can reject any submitted time entry."""
        entry = TimeEntry.objects.create(
            user=self.freelancer, project=self.project,
            date=date.today(), hours=Decimal('4.00'),
            description='Admin rejects', status=TimeEntry.Status.SUBMITTED
        )
        self.client.login(username='admin', password='testpass123')
        response = self.client.post(
            reverse('timetracker:timeentry_reject', args=[entry.pk])
        )
        self.assertEqual(response.status_code, 302)
        entry.refresh_from_db()
        self.assertEqual(entry.status, TimeEntry.Status.REJECTED)

    def test_reject_draft_entry_fails(self):
        """Test that rejecting a DRAFT entry returns 404."""
        entry = TimeEntry.objects.create(
            user=self.freelancer, project=self.project,
            date=date.today(), hours=Decimal('8.00'),
            description='Still draft', status=TimeEntry.Status.DRAFT
        )
        self.client.login(username='teamlead', password='testpass123')
        response = self.client.post(
            reverse('timetracker:timeentry_reject', args=[entry.pk])
        )
        self.assertEqual(response.status_code, 404)


class TimeEntryDeleteTests(TestCase):
    """Test time entry deletion."""

    def setUp(self):
        self.client = TestClient()
        self.admin = User.objects.create_user(
            username='admin', password='testpass123',
            role=User.Role.ADMIN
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
            start_date=date.today(), created_by=self.admin
        )
        self.project.assigned_freelancers.add(self.freelancer)

    def test_delete_own_draft_entry(self):
        """Test freelancer can delete their own DRAFT entry."""
        entry = TimeEntry.objects.create(
            user=self.freelancer, project=self.project,
            date=date.today(), hours=Decimal('8.00'),
            description='To be deleted', status=TimeEntry.Status.DRAFT
        )
        self.client.login(username='freelancer', password='testpass123')
        response = self.client.post(
            reverse('timetracker:timeentry_delete', args=[entry.pk])
        )
        self.assertEqual(response.status_code, 302)
        self.assertFalse(TimeEntry.objects.filter(pk=entry.pk).exists())

    def test_cannot_delete_submitted_entry(self):
        """Test freelancer cannot delete a SUBMITTED entry."""
        entry = TimeEntry.objects.create(
            user=self.freelancer, project=self.project,
            date=date.today(), hours=Decimal('8.00'),
            description='Submitted entry', status=TimeEntry.Status.SUBMITTED
        )
        self.client.login(username='freelancer', password='testpass123')
        response = self.client.post(
            reverse('timetracker:timeentry_delete', args=[entry.pk])
        )
        self.assertEqual(response.status_code, 404)
        self.assertTrue(TimeEntry.objects.filter(pk=entry.pk).exists())

    def test_cannot_delete_others_entry(self):
        """Test freelancer cannot delete another user's entry."""
        other = User.objects.create_user(
            username='other', password='testpass123',
            role=User.Role.FREELANCER, hourly_rate=Decimal('50.00')
        )
        entry = TimeEntry.objects.create(
            user=other, project=self.project,
            date=date.today(), hours=Decimal('8.00'),
            description='Other person entry', status=TimeEntry.Status.DRAFT
        )
        self.client.login(username='freelancer', password='testpass123')
        response = self.client.post(
            reverse('timetracker:timeentry_delete', args=[entry.pk])
        )
        self.assertEqual(response.status_code, 404)
        self.assertTrue(TimeEntry.objects.filter(pk=entry.pk).exists())


class ApprovalPermissionTests(TestCase):
    """Test approval list access control."""

    def setUp(self):
        self.client = TestClient()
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

    def test_approval_list_admin_access(self):
        """Test admin can access approval list."""
        self.client.login(username='admin', password='testpass123')
        response = self.client.get(reverse('timetracker:approval_list'))
        self.assertEqual(response.status_code, 200)

    def test_approval_list_teamlead_access(self):
        """Test team lead can access approval list."""
        self.client.login(username='teamlead', password='testpass123')
        response = self.client.get(reverse('timetracker:approval_list'))
        self.assertEqual(response.status_code, 200)

    def test_approval_list_freelancer_denied(self):
        """Test freelancer cannot access approval list."""
        self.client.login(username='freelancer', password='testpass123')
        response = self.client.get(reverse('timetracker:approval_list'))
        self.assertEqual(response.status_code, 302)


class TimeEntryFormTests(TestCase):
    """Test TimeEntry form validation."""

    def setUp(self):
        self.admin = User.objects.create_user(
            username='admin', password='testpass123',
            role=User.Role.ADMIN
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
            start_date=date.today(), created_by=self.admin
        )
        self.project.assigned_freelancers.add(self.freelancer)

    def test_form_requires_hours_or_time_range(self):
        """Test form requires either hours or start/end time."""
        from apps.timetracker.forms import TimeEntryForm
        form = TimeEntryForm(data={
            'project': self.project.pk,
            'date': date.today().isoformat(),
            'description': 'No time info',
        }, user=self.freelancer)
        self.assertFalse(form.is_valid())

    def test_form_valid_with_time_range(self):
        """Test form is valid with start and end time."""
        from apps.timetracker.forms import TimeEntryForm
        form = TimeEntryForm(data={
            'project': self.project.pk,
            'date': date.today().isoformat(),
            'start_time': '09:00',
            'end_time': '17:00',
            'description': 'Time range entry',
        }, user=self.freelancer)
        self.assertTrue(form.is_valid())

    def test_form_valid_with_manual_hours(self):
        """Test form is valid with manual hours."""
        from apps.timetracker.forms import TimeEntryForm
        form = TimeEntryForm(data={
            'project': self.project.pk,
            'date': date.today().isoformat(),
            'hours': '8.00',
            'description': 'Manual hours',
        }, user=self.freelancer)
        self.assertTrue(form.is_valid())

    def test_form_incomplete_time_range(self):
        """Test form rejects only start_time without end_time."""
        from apps.timetracker.forms import TimeEntryForm
        form = TimeEntryForm(data={
            'project': self.project.pk,
            'date': date.today().isoformat(),
            'start_time': '09:00',
            'description': 'Missing end time',
        }, user=self.freelancer)
        self.assertFalse(form.is_valid())
