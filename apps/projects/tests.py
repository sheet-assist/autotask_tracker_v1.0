from django.test import TestCase, Client as TestClient
from django.urls import reverse
from django.db import IntegrityError
from datetime import date
from decimal import Decimal

from apps.accounts.models import User
from apps.clients.models import Client
from apps.projects.models import Project, ProjectAssignment
from apps.timetracker.models import TimeEntry


class ProjectModelTests(TestCase):
    """Test Project model functionality."""

    def setUp(self):
        self.admin = User.objects.create_user(
            username='admin', password='testpass123',
            role=User.Role.ADMIN, hourly_rate=Decimal('100.00')
        )
        self.freelancer = User.objects.create_user(
            username='freelancer', password='testpass123',
            role=User.Role.FREELANCER, hourly_rate=Decimal('50.00')
        )
        self.client_obj = Client.objects.create(
            name='Test Client', created_by=self.admin
        )

    def test_project_creation(self):
        project = Project.objects.create(
            name='Test Project', client=self.client_obj,
            start_date=date.today(), budget_hours=Decimal('100.00'),
            budget_amount=Decimal('5000.00'), created_by=self.admin
        )
        self.assertEqual(project.name, 'Test Project')
        self.assertEqual(project.status, Project.Status.ACTIVE)
        self.assertEqual(project.work_status, Project.WorkStatus.PENDING)

    def test_project_str(self):
        project = Project.objects.create(
            name='My Project', client=self.client_obj,
            start_date=date.today(), created_by=self.admin
        )
        self.assertEqual(str(project), 'My Project - Test Client')

    def test_project_manager_active(self):
        Project.objects.create(
            name='Active', client=self.client_obj,
            start_date=date.today(), status='ACTIVE', created_by=self.admin
        )
        Project.objects.create(
            name='Completed', client=self.client_obj,
            start_date=date.today(), status='COMPLETED', created_by=self.admin
        )
        active = Project.objects.active()
        self.assertEqual(active.count(), 1)
        self.assertEqual(active.first().name, 'Active')

    def test_project_manager_for_user(self):
        project = Project.objects.create(
            name='Assigned', client=self.client_obj,
            start_date=date.today(), created_by=self.admin
        )
        project.assigned_freelancers.add(self.freelancer)

        Project.objects.create(
            name='Unassigned', client=self.client_obj,
            start_date=date.today(), created_by=self.admin
        )

        user_projects = Project.objects.for_user(self.freelancer)
        self.assertEqual(user_projects.count(), 1)
        self.assertEqual(user_projects.first().name, 'Assigned')

    def test_get_hours_used(self):
        project = Project.objects.create(
            name='Test', client=self.client_obj,
            start_date=date.today(), budget_hours=Decimal('100.00'),
            budget_amount=Decimal('5000.00'), created_by=self.admin
        )
        project.assigned_freelancers.add(self.freelancer)

        # Only approved entries count
        TimeEntry.objects.create(
            user=self.freelancer, project=project, date=date.today(),
            hours=Decimal('8.00'), hourly_rate=Decimal('50.00'),
            billable_amount=Decimal('400.00'), status='APPROVED'
        )
        TimeEntry.objects.create(
            user=self.freelancer, project=project, date=date.today(),
            hours=Decimal('4.00'), hourly_rate=Decimal('50.00'),
            billable_amount=Decimal('200.00'), status='DRAFT'
        )
        self.assertEqual(project.get_hours_used(), Decimal('8.00'))

    def test_get_budget_remaining(self):
        project = Project.objects.create(
            name='Test', client=self.client_obj,
            start_date=date.today(), budget_hours=Decimal('100.00'),
            budget_amount=Decimal('5000.00'), created_by=self.admin
        )
        project.assigned_freelancers.add(self.freelancer)

        TimeEntry.objects.create(
            user=self.freelancer, project=project, date=date.today(),
            hours=Decimal('10.00'), hourly_rate=Decimal('50.00'),
            billable_amount=Decimal('500.00'), status='APPROVED'
        )
        self.assertEqual(project.get_budget_remaining(), Decimal('4500.00'))

    def test_get_budget_percentage(self):
        project = Project.objects.create(
            name='Test', client=self.client_obj,
            start_date=date.today(), budget_amount=Decimal('1000.00'),
            created_by=self.admin
        )
        project.assigned_freelancers.add(self.freelancer)

        TimeEntry.objects.create(
            user=self.freelancer, project=project, date=date.today(),
            hours=Decimal('5.00'), hourly_rate=Decimal('50.00'),
            billable_amount=Decimal('250.00'), status='APPROVED'
        )
        self.assertEqual(project.get_budget_percentage(), 25.0)

    def test_is_over_budget(self):
        project = Project.objects.create(
            name='Test', client=self.client_obj,
            start_date=date.today(), budget_amount=Decimal('100.00'),
            created_by=self.admin
        )
        project.assigned_freelancers.add(self.freelancer)

        TimeEntry.objects.create(
            user=self.freelancer, project=project, date=date.today(),
            hours=Decimal('10.00'), hourly_rate=Decimal('50.00'),
            billable_amount=Decimal('500.00'), status='APPROVED'
        )
        self.assertTrue(project.is_over_budget())


class ProjectAssignmentTests(TestCase):
    """Test ProjectAssignment functionality."""

    def setUp(self):
        self.admin = User.objects.create_user(
            username='admin', password='testpass123', role=User.Role.ADMIN
        )
        self.freelancer = User.objects.create_user(
            username='freelancer', password='testpass123', role=User.Role.FREELANCER
        )
        self.client_obj = Client.objects.create(name='Test Client', created_by=self.admin)
        self.project = Project.objects.create(
            name='Test Project', client=self.client_obj,
            start_date=date.today(), created_by=self.admin
        )

    def test_assign_freelancer_and_primary(self):
        ProjectAssignment.objects.create(
            project=self.project, freelancer=self.freelancer, is_primary=True
        )
        self.assertIn(self.freelancer, self.project.assigned_freelancers.all())
        self.assertEqual(self.project.primary_freelancer, self.freelancer)

    def test_unique_assignment_constraint(self):
        ProjectAssignment.objects.create(
            project=self.project, freelancer=self.freelancer
        )
        with self.assertRaises(IntegrityError):
            ProjectAssignment.objects.create(
                project=self.project, freelancer=self.freelancer
            )


class ProjectViewTests(TestCase):
    """Test Project views."""

    def setUp(self):
        self.client = TestClient()
        self.admin = User.objects.create_user(
            username='admin', password='testpass123',
            role=User.Role.ADMIN, email='admin@test.com'
        )
        self.team_lead = User.objects.create_user(
            username='teamlead', password='testpass123',
            role=User.Role.TEAM_LEAD, email='lead@test.com'
        )
        self.freelancer = User.objects.create_user(
            username='freelancer', password='testpass123',
            role=User.Role.FREELANCER, email='free@test.com',
            team_lead=self.team_lead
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

    def test_project_list_admin_sees_all(self):
        # Create a second project not assigned to freelancer
        Project.objects.create(
            name='Other Project', client=self.client_obj,
            start_date=date.today(), created_by=self.admin
        )
        self.client.login(username='admin', password='testpass123')
        response = self.client.get(reverse('projects:project_list'))
        self.assertEqual(response.status_code, 200)
        # Admin sees all projects
        self.assertEqual(len(response.context['projects']), 2)

    def test_project_list_freelancer_sees_assigned_only(self):
        Project.objects.create(
            name='Other Project', client=self.client_obj,
            start_date=date.today(), created_by=self.admin
        )
        self.client.login(username='freelancer', password='testpass123')
        response = self.client.get(reverse('projects:project_list'))
        self.assertEqual(response.status_code, 200)
        # Freelancer sees only assigned project
        self.assertEqual(len(response.context['projects']), 1)

    def test_project_detail_view(self):
        self.client.login(username='admin', password='testpass123')
        response = self.client.get(
            reverse('projects:project_detail', args=[self.project.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test Project')

    def test_project_create_admin(self):
        self.client.login(username='admin', password='testpass123')
        response = self.client.post(reverse('projects:project_create'), {
            'name': 'New Project',
            'client': self.client_obj.pk,
            'start_date': date.today().isoformat(),
            'budget_hours': '50.00',
            'budget_amount': '2500.00',
            'status': 'ACTIVE',
            'work_status': 'PENDING',
            'priority': 'NORMAL',
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Project.objects.filter(name='New Project').exists())

    def test_project_create_freelancer_denied(self):
        self.client.login(username='freelancer', password='testpass123')
        response = self.client.get(reverse('projects:project_create'))
        self.assertEqual(response.status_code, 302)

    def test_project_update_teamlead(self):
        self.client.login(username='teamlead', password='testpass123')
        response = self.client.post(
            reverse('projects:project_update', args=[self.project.pk]),
            {
                'name': 'Updated Project',
                'client': self.client_obj.pk,
                'start_date': date.today().isoformat(),
                'budget_hours': '100.00',
                'budget_amount': '5000.00',
                'status': 'ACTIVE',
                'work_status': 'WORKING',
                'priority': 'NORMAL',
            }
        )
        self.assertEqual(response.status_code, 302)
        self.project.refresh_from_db()
        self.assertEqual(self.project.name, 'Updated Project')

    def test_project_update_freelancer_denied(self):
        self.client.login(username='freelancer', password='testpass123')
        response = self.client.get(
            reverse('projects:project_update', args=[self.project.pk])
        )
        self.assertEqual(response.status_code, 302)

    def test_project_work_status_update(self):
        self.client.login(username='freelancer', password='testpass123')
        response = self.client.post(
            reverse('projects:project_update_status', args=[self.project.pk]),
            {'work_status': Project.WorkStatus.WORKING}
        )
        self.assertEqual(response.status_code, 302)
        self.project.refresh_from_db()
        self.assertEqual(self.project.work_status, Project.WorkStatus.WORKING)
