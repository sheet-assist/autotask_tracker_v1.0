from django.test import TestCase, Client as TestClient
from django.urls import reverse
from decimal import Decimal

from apps.accounts.models import User
from apps.accounts.forms import UserCreateForm, UserUpdateForm, ProfileUpdateForm, PasswordResetForm


class UserModelTests(TestCase):
    """Test User model functionality."""

    def test_create_user_default_role(self):
        user = User.objects.create_user(username='testuser', password='testpass123')
        self.assertEqual(user.role, User.Role.FREELANCER)

    def test_user_role_properties(self):
        admin = User.objects.create_user(username='admin', password='pass', role=User.Role.ADMIN)
        lead = User.objects.create_user(username='lead', password='pass', role=User.Role.TEAM_LEAD)
        freelancer = User.objects.create_user(username='free', password='pass', role=User.Role.FREELANCER)

        self.assertTrue(admin.is_admin)
        self.assertFalse(admin.is_team_lead)
        self.assertFalse(admin.is_freelancer)

        self.assertFalse(lead.is_admin)
        self.assertTrue(lead.is_team_lead)
        self.assertFalse(lead.is_freelancer)

        self.assertFalse(freelancer.is_admin)
        self.assertFalse(freelancer.is_team_lead)
        self.assertTrue(freelancer.is_freelancer)

    def test_get_full_name_or_username(self):
        user1 = User.objects.create_user(
            username='jdoe', password='pass',
            first_name='John', last_name='Doe'
        )
        user2 = User.objects.create_user(username='noname', password='pass')

        self.assertEqual(user1.get_full_name_or_username(), 'John Doe')
        self.assertEqual(user2.get_full_name_or_username(), 'noname')

    def test_team_lead_assignment(self):
        lead = User.objects.create_user(username='lead', password='pass', role=User.Role.TEAM_LEAD)
        freelancer = User.objects.create_user(
            username='free', password='pass',
            role=User.Role.FREELANCER, team_lead=lead
        )
        self.assertEqual(freelancer.team_lead, lead)
        self.assertIn(freelancer, lead.team_members.all())

    def test_hourly_rate_default(self):
        user = User.objects.create_user(username='testuser', password='pass')
        self.assertEqual(user.hourly_rate, Decimal('0.00'))

    def test_user_str_with_full_name(self):
        user = User.objects.create_user(
            username='jdoe', password='pass',
            first_name='John', last_name='Doe', role=User.Role.FREELANCER
        )
        self.assertEqual(str(user), 'John Doe (Freelancer)')

    def test_user_str_without_full_name(self):
        user = User.objects.create_user(username='jdoe', password='pass', role=User.Role.ADMIN)
        self.assertEqual(str(user), 'jdoe (Admin)')


class AuthViewTests(TestCase):
    """Test authentication views."""

    def setUp(self):
        self.client = TestClient()
        self.user = User.objects.create_user(
            username='testuser', password='testpass123',
            role=User.Role.FREELANCER
        )

    def test_login_page_loads(self):
        response = self.client.get(reverse('accounts:login'))
        self.assertEqual(response.status_code, 200)

    def test_login_valid_credentials(self):
        response = self.client.post(reverse('accounts:login'), {
            'username': 'testuser',
            'password': 'testpass123',
        })
        self.assertEqual(response.status_code, 302)

    def test_login_invalid_credentials(self):
        response = self.client.post(reverse('accounts:login'), {
            'username': 'testuser',
            'password': 'wrongpassword',
        })
        self.assertEqual(response.status_code, 200)

    def test_logout(self):
        self.client.login(username='testuser', password='testpass123')
        response = self.client.post(reverse('accounts:logout'))
        self.assertEqual(response.status_code, 302)

    def test_unauthenticated_redirect(self):
        response = self.client.get(reverse('accounts:profile'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('login', response.url)


class ProfileViewTests(TestCase):
    """Test profile views."""

    def setUp(self):
        self.client = TestClient()
        self.user = User.objects.create_user(
            username='testuser', password='testpass123',
            first_name='John', last_name='Doe',
            email='john@test.com', role=User.Role.FREELANCER
        )
        self.client.login(username='testuser', password='testpass123')

    def test_profile_view_authenticated(self):
        response = self.client.get(reverse('accounts:profile'))
        self.assertEqual(response.status_code, 200)

    def test_profile_update(self):
        response = self.client.post(reverse('accounts:profile_edit'), {
            'first_name': 'Jane',
            'last_name': 'Smith',
            'email': 'jane@test.com',
        })
        self.assertEqual(response.status_code, 302)
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, 'Jane')
        self.assertEqual(self.user.last_name, 'Smith')
        self.assertEqual(self.user.email, 'jane@test.com')

    def test_profile_shows_user_data(self):
        response = self.client.get(reverse('accounts:profile'))
        self.assertContains(response, 'John')
        self.assertContains(response, 'Doe')


class UserManagementViewTests(TestCase):
    """Test admin-only user management views."""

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

    def test_user_list_admin_access(self):
        self.client.login(username='admin', password='testpass123')
        response = self.client.get(reverse('accounts:user_list'))
        self.assertEqual(response.status_code, 200)

    def test_user_list_freelancer_denied(self):
        self.client.login(username='freelancer', password='testpass123')
        response = self.client.get(reverse('accounts:user_list'))
        self.assertEqual(response.status_code, 302)

    def test_user_list_teamlead_denied(self):
        self.client.login(username='teamlead', password='testpass123')
        response = self.client.get(reverse('accounts:user_list'))
        self.assertEqual(response.status_code, 302)

    def test_user_create_admin(self):
        self.client.login(username='admin', password='testpass123')
        response = self.client.post(reverse('accounts:user_create'), {
            'username': 'newuser',
            'email': 'new@test.com',
            'first_name': 'New',
            'last_name': 'User',
            'role': User.Role.FREELANCER,
            'hourly_rate': '25.00',
            'team_lead': self.team_lead.pk,
            'is_active': True,
            'password1': 'securepass123!',
            'password2': 'securepass123!',
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(User.objects.filter(username='newuser').exists())

    def test_user_update_admin(self):
        self.client.login(username='admin', password='testpass123')
        response = self.client.post(
            reverse('accounts:user_update', args=[self.freelancer.pk]),
            {
                'username': 'freelancer',
                'email': 'free@test.com',
                'first_name': 'Updated',
                'last_name': 'Name',
                'role': User.Role.FREELANCER,
                'hourly_rate': '75.00',
                'team_lead': self.team_lead.pk,
                'is_active': True,
            }
        )
        self.assertEqual(response.status_code, 302)
        self.freelancer.refresh_from_db()
        self.assertEqual(self.freelancer.hourly_rate, Decimal('75.00'))

    def test_user_toggle_active(self):
        self.client.login(username='admin', password='testpass123')
        response = self.client.post(
            reverse('accounts:user_toggle_active', args=[self.freelancer.pk])
        )
        self.assertEqual(response.status_code, 302)
        self.freelancer.refresh_from_db()
        self.assertFalse(self.freelancer.is_active)

    def test_user_detail_admin(self):
        self.client.login(username='admin', password='testpass123')
        response = self.client.get(
            reverse('accounts:user_detail', args=[self.freelancer.pk])
        )
        self.assertEqual(response.status_code, 200)

    def test_user_reset_password(self):
        self.client.login(username='admin', password='testpass123')
        response = self.client.post(
            reverse('accounts:user_reset_password', args=[self.freelancer.pk]),
            {
                'new_password1': 'newsecurepass123!',
                'new_password2': 'newsecurepass123!',
            }
        )
        self.assertEqual(response.status_code, 302)
        self.freelancer.refresh_from_db()
        self.assertTrue(self.freelancer.check_password('newsecurepass123!'))


class UserFormTests(TestCase):
    """Test user form validations."""

    def setUp(self):
        self.team_lead = User.objects.create_user(
            username='teamlead', password='testpass123',
            role=User.Role.TEAM_LEAD, email='lead@test.com'
        )

    def test_create_form_freelancer_requires_team_lead(self):
        form = UserCreateForm(data={
            'username': 'newuser',
            'email': 'new@test.com',
            'first_name': 'New',
            'last_name': 'User',
            'role': User.Role.FREELANCER,
            'hourly_rate': '25.00',
            'is_active': True,
            'password1': 'securepass123!',
            'password2': 'securepass123!',
        })
        self.assertFalse(form.is_valid())
        self.assertIn('team_lead', form.errors)

    def test_create_form_valid_freelancer(self):
        form = UserCreateForm(data={
            'username': 'newuser',
            'email': 'new@test.com',
            'first_name': 'New',
            'last_name': 'User',
            'role': User.Role.FREELANCER,
            'hourly_rate': '25.00',
            'team_lead': self.team_lead.pk,
            'is_active': True,
            'password1': 'securepass123!',
            'password2': 'securepass123!',
        })
        self.assertTrue(form.is_valid())

    def test_create_form_password_mismatch(self):
        form = UserCreateForm(data={
            'username': 'newuser',
            'email': 'new@test.com',
            'role': User.Role.ADMIN,
            'hourly_rate': '25.00',
            'is_active': True,
            'password1': 'securepass123!',
            'password2': 'differentpass123!',
        })
        self.assertFalse(form.is_valid())

    def test_password_reset_form_mismatch(self):
        form = PasswordResetForm(data={
            'new_password1': 'password123!',
            'new_password2': 'different123!',
        })
        self.assertFalse(form.is_valid())

    def test_password_reset_form_valid(self):
        form = PasswordResetForm(data={
            'new_password1': 'securepass123!',
            'new_password2': 'securepass123!',
        })
        self.assertTrue(form.is_valid())

    def test_profile_update_form_email_required(self):
        form = ProfileUpdateForm(data={
            'first_name': 'John',
            'last_name': 'Doe',
            'email': '',
        })
        self.assertFalse(form.is_valid())
        self.assertIn('email', form.errors)


class MixinTests(TestCase):
    """Test permission mixins via protected views."""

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

    def test_admin_required_allows_admin(self):
        self.client.login(username='admin', password='testpass123')
        response = self.client.get(reverse('accounts:user_list'))
        self.assertEqual(response.status_code, 200)

    def test_admin_required_blocks_freelancer(self):
        self.client.login(username='freelancer', password='testpass123')
        response = self.client.get(reverse('accounts:user_list'))
        self.assertEqual(response.status_code, 302)

    def test_team_lead_required_allows_both(self):
        # Admin can access team-lead-protected views
        self.client.login(username='admin', password='testpass123')
        response = self.client.get(reverse('timetracker:approval_list'))
        self.assertEqual(response.status_code, 200)

        # Team lead can too
        self.client.login(username='teamlead', password='testpass123')
        response = self.client.get(reverse('timetracker:approval_list'))
        self.assertEqual(response.status_code, 200)

    def test_team_lead_required_blocks_freelancer(self):
        self.client.login(username='freelancer', password='testpass123')
        response = self.client.get(reverse('timetracker:approval_list'))
        self.assertEqual(response.status_code, 302)
