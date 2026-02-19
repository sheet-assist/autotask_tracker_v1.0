from django.test import TestCase, Client as TestClient
from django.urls import reverse
from datetime import date
from decimal import Decimal

from apps.accounts.models import User
from apps.clients.models import Client
from apps.projects.models import Project
from apps.clients.forms import ClientForm


class ClientModelTests(TestCase):
    """Test Client model functionality."""

    def setUp(self):
        self.admin = User.objects.create_user(
            username='admin', password='testpass123',
            role=User.Role.ADMIN
        )

    def test_client_creation(self):
        client = Client.objects.create(
            name='Test Corp',
            email='info@testcorp.com',
            phone='555-0100',
            company='Test Corporation',
            created_by=self.admin
        )
        self.assertEqual(client.name, 'Test Corp')
        self.assertEqual(client.email, 'info@testcorp.com')
        self.assertTrue(client.is_active)

    def test_client_str(self):
        client = Client.objects.create(name='Acme Inc', created_by=self.admin)
        self.assertEqual(str(client), 'Acme Inc')

    def test_get_active_projects_count(self):
        client = Client.objects.create(name='Test Client', created_by=self.admin)
        Project.objects.create(
            name='Active Project', client=client,
            start_date=date.today(), status='ACTIVE',
            budget_hours=10, budget_amount=1000, created_by=self.admin
        )
        Project.objects.create(
            name='Completed Project', client=client,
            start_date=date.today(), status='COMPLETED',
            budget_hours=10, budget_amount=500, created_by=self.admin
        )
        self.assertEqual(client.get_active_projects_count(), 1)

    def test_get_total_budget(self):
        client = Client.objects.create(name='Test Client', created_by=self.admin)
        Project.objects.create(
            name='Project A', client=client,
            start_date=date.today(), status='ACTIVE',
            budget_hours=10, budget_amount=Decimal('1000.00'),
            created_by=self.admin
        )
        Project.objects.create(
            name='Project B', client=client,
            start_date=date.today(), status='ACTIVE',
            budget_hours=20, budget_amount=Decimal('2000.00'),
            created_by=self.admin
        )
        Project.objects.create(
            name='Inactive Project', client=client,
            start_date=date.today(), status='COMPLETED',
            budget_hours=50, budget_amount=Decimal('5000.00'),
            created_by=self.admin
        )
        self.assertEqual(client.get_total_budget(), Decimal('3000.00'))


class ClientViewTests(TestCase):
    """Test Client views."""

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
            name='Test Client', email='client@test.com',
            created_by=self.admin
        )

    def test_client_list_authenticated(self):
        self.client.login(username='freelancer', password='testpass123')
        response = self.client.get(reverse('clients:client_list'))
        self.assertEqual(response.status_code, 200)

    def test_client_list_unauthenticated(self):
        response = self.client.get(reverse('clients:client_list'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('login', response.url)

    def test_client_detail_view(self):
        self.client.login(username='admin', password='testpass123')
        response = self.client.get(
            reverse('clients:client_detail', args=[self.client_obj.pk])
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test Client')

    def test_client_create_admin(self):
        self.client.login(username='admin', password='testpass123')
        response = self.client.post(reverse('clients:client_create'), {
            'name': 'New Client',
            'email': 'new@client.com',
            'phone': '555-0200',
            'is_active': True,
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Client.objects.filter(name='New Client').exists())

    def test_client_create_freelancer_denied(self):
        self.client.login(username='freelancer', password='testpass123')
        response = self.client.get(reverse('clients:client_create'))
        self.assertEqual(response.status_code, 302)

    def test_client_create_teamlead_denied(self):
        self.client.login(username='teamlead', password='testpass123')
        response = self.client.get(reverse('clients:client_create'))
        self.assertEqual(response.status_code, 302)

    def test_client_update_admin(self):
        self.client.login(username='admin', password='testpass123')
        response = self.client.post(
            reverse('clients:client_update', args=[self.client_obj.pk]),
            {
                'name': 'Updated Client',
                'email': 'updated@client.com',
                'is_active': True,
            }
        )
        self.assertEqual(response.status_code, 302)
        self.client_obj.refresh_from_db()
        self.assertEqual(self.client_obj.name, 'Updated Client')

    def test_client_update_freelancer_denied(self):
        self.client.login(username='freelancer', password='testpass123')
        response = self.client.get(
            reverse('clients:client_update', args=[self.client_obj.pk])
        )
        self.assertEqual(response.status_code, 302)


class ClientFormTests(TestCase):
    """Test Client form validations."""

    def test_valid_client_form(self):
        form = ClientForm(data={
            'name': 'Test Client',
            'email': 'test@client.com',
            'phone': '555-0100',
            'is_active': True,
        })
        self.assertTrue(form.is_valid())

    def test_client_form_name_required(self):
        form = ClientForm(data={
            'name': '',
            'email': 'test@client.com',
            'is_active': True,
        })
        self.assertFalse(form.is_valid())
        self.assertIn('name', form.errors)
