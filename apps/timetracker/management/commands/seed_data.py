"""
Management command to seed the database with sample data for testing.
"""
from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta, date
from decimal import Decimal

from apps.accounts.models import User
from apps.clients.models import Client
from apps.projects.models import Project
from apps.timetracker.models import TimeEntry, Comment


class Command(BaseCommand):
    help = 'Seeds the database with sample data for testing'

    def add_arguments(self, parser):
        parser.add_argument(
            '--flush',
            action='store_true',
            help='Delete all existing data before seeding',
        )

    def handle(self, *args, **options):
        if options['flush']:
            self.stdout.write(self.style.WARNING('Flushing existing data...'))
            TimeEntry.objects.all().delete()
            Comment.objects.all().delete()
            Project.objects.all().delete()
            Client.objects.all().delete()
            User.objects.filter(is_superuser=False).delete()
            self.stdout.write(self.style.SUCCESS('✓ Data flushed'))

        self.stdout.write(self.style.SUCCESS('Starting data seeding...'))

        # Create Users
        self.stdout.write('Creating users...')

        # Admin
        admin, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'first_name': 'Admin',
                'last_name': 'User',
                'email': 'admin@autotask.com',
                'role': User.Role.ADMIN,
                'hourly_rate': Decimal('100.00'),
                'is_staff': True,
                'is_superuser': True,
            }
        )
        if created:
            admin.set_password('admin123')
            admin.save()
            self.stdout.write(self.style.SUCCESS('  ✓ Admin user created'))
        else:
            self.stdout.write(self.style.WARNING('  - Admin user already exists'))

        # Team Lead
        team_lead, created = User.objects.get_or_create(
            username='john_lead',
            defaults={
                'first_name': 'John',
                'last_name': 'Smith',
                'email': 'john.smith@autotask.com',
                'role': User.Role.TEAM_LEAD,
                'hourly_rate': Decimal('75.00'),
            }
        )
        if created:
            team_lead.set_password('lead123')
            team_lead.save()
            self.stdout.write(self.style.SUCCESS('  ✓ Team Lead created'))

        # Freelancers
        freelancer1, created = User.objects.get_or_create(
            username='sarah_dev',
            defaults={
                'first_name': 'Sarah',
                'last_name': 'Johnson',
                'email': 'sarah.johnson@autotask.com',
                'role': User.Role.FREELANCER,
                'hourly_rate': Decimal('60.00'),
                'team_lead': team_lead,
            }
        )
        if created:
            freelancer1.set_password('free123')
            freelancer1.save()
            self.stdout.write(self.style.SUCCESS('  ✓ Freelancer 1 created'))

        freelancer2, created = User.objects.get_or_create(
            username='mike_designer',
            defaults={
                'first_name': 'Mike',
                'last_name': 'Chen',
                'email': 'mike.chen@autotask.com',
                'role': User.Role.FREELANCER,
                'hourly_rate': Decimal('55.00'),
                'team_lead': team_lead,
            }
        )
        if created:
            freelancer2.set_password('free123')
            freelancer2.save()
            self.stdout.write(self.style.SUCCESS('  ✓ Freelancer 2 created'))

        # Create Clients
        self.stdout.write('Creating clients...')

        client1, created = Client.objects.get_or_create(
            name='Acme Corporation',
            defaults={
                'email': 'contact@acmecorp.com',
                'phone': '(555) 123-4567',
                'company': 'Acme Corp',
                'address': '123 Business St, Tech City, TC 12345',
                'created_by': admin,
                'is_active': True,
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS('  ✓ Acme Corporation created'))

        client2, created = Client.objects.get_or_create(
            name='TechStart Inc',
            defaults={
                'email': 'hello@techstart.com',
                'phone': '(555) 987-6543',
                'company': 'TechStart Inc',
                'address': '456 Innovation Ave, Startup Valley, SV 67890',
                'created_by': admin,
                'is_active': True,
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS('  ✓ TechStart Inc created'))

        client3, created = Client.objects.get_or_create(
            name='Global Solutions Ltd',
            defaults={
                'email': 'info@globalsolutions.com',
                'phone': '(555) 555-0100',
                'company': 'Global Solutions',
                'address': '789 Corporate Blvd, Metro City, MC 11111',
                'created_by': admin,
                'is_active': True,
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS('  ✓ Global Solutions Ltd created'))

        # Create Projects
        self.stdout.write('Creating projects...')

        project1, created = Project.objects.get_or_create(
            name='Website Redesign',
            defaults={
                'client': client1,
                'description': 'Complete redesign of company website with modern UI/UX',
                'start_date': date.today() - timedelta(days=30),
                'end_date': date.today() + timedelta(days=30),
                'budget_hours': Decimal('120.00'),
                'budget_amount': Decimal('7200.00'),
                'status': 'ACTIVE',
                'created_by': admin,
            }
        )
        if created:
            project1.assigned_freelancers.add(freelancer1, freelancer2)
            self.stdout.write(self.style.SUCCESS('  ✓ Website Redesign project created'))

        project2, created = Project.objects.get_or_create(
            name='Mobile App Development',
            defaults={
                'client': client2,
                'description': 'Native iOS and Android app for customer engagement',
                'start_date': date.today() - timedelta(days=45),
                'end_date': date.today() + timedelta(days=60),
                'budget_hours': Decimal('200.00'),
                'budget_amount': Decimal('12000.00'),
                'status': 'ACTIVE',
                'created_by': admin,
            }
        )
        if created:
            project2.assigned_freelancers.add(freelancer1)
            self.stdout.write(self.style.SUCCESS('  ✓ Mobile App Development project created'))

        project3, created = Project.objects.get_or_create(
            name='API Integration',
            defaults={
                'client': client3,
                'description': 'Integrate third-party payment and CRM APIs',
                'start_date': date.today() - timedelta(days=15),
                'end_date': date.today() + timedelta(days=45),
                'budget_hours': Decimal('80.00'),
                'budget_amount': Decimal('4800.00'),
                'status': 'ACTIVE',
                'created_by': admin,
            }
        )
        if created:
            project3.assigned_freelancers.add(freelancer2)
            self.stdout.write(self.style.SUCCESS('  ✓ API Integration project created'))

        project4, created = Project.objects.get_or_create(
            name='Database Migration',
            defaults={
                'client': client1,
                'description': 'Migrate legacy database to PostgreSQL',
                'start_date': date.today() - timedelta(days=60),
                'end_date': date.today() - timedelta(days=10),
                'budget_hours': Decimal('60.00'),
                'budget_amount': Decimal('3600.00'),
                'status': 'COMPLETED',
                'created_by': admin,
            }
        )
        if created:
            project4.assigned_freelancers.add(freelancer1)
            self.stdout.write(self.style.SUCCESS('  ✓ Database Migration project created'))

        # Create Time Entries
        self.stdout.write('Creating time entries...')

        time_entries_data = [
            # Recent entries (last 7 days) - Mix of statuses
            (freelancer1, project1, date.today() - timedelta(days=1), Decimal('4.5'), 'Implemented responsive navigation menu', 'SUBMITTED'),
            (freelancer1, project1, date.today() - timedelta(days=2), Decimal('6.0'), 'Created homepage hero section with animations', 'APPROVED'),
            (freelancer1, project2, date.today() - timedelta(days=3), Decimal('5.5'), 'Built user authentication screens', 'APPROVED'),
            (freelancer2, project1, date.today() - timedelta(days=1), Decimal('3.5'), 'Designed color scheme and typography system', 'DRAFT'),
            (freelancer2, project3, date.today() - timedelta(days=2), Decimal('7.0'), 'Integrated Stripe payment API', 'SUBMITTED'),
            (freelancer2, project3, date.today() - timedelta(days=4), Decimal('4.0'), 'Configured API authentication', 'APPROVED'),

            # Older entries (1-2 weeks ago) - Mostly approved
            (freelancer1, project1, date.today() - timedelta(days=7), Decimal('8.0'), 'Set up project structure and dependencies', 'APPROVED'),
            (freelancer1, project2, date.today() - timedelta(days=8), Decimal('6.5'), 'Implemented push notification service', 'APPROVED'),
            (freelancer1, project2, date.today() - timedelta(days=10), Decimal('5.0'), 'Created app navigation flow', 'APPROVED'),
            (freelancer2, project1, date.today() - timedelta(days=9), Decimal('7.5'), 'Designed all page layouts in Figma', 'APPROVED'),
            (freelancer2, project3, date.today() - timedelta(days=11), Decimal('6.0'), 'Initial API documentation review', 'APPROVED'),

            # Completed project entries
            (freelancer1, project4, date.today() - timedelta(days=30), Decimal('10.0'), 'Database schema analysis', 'APPROVED'),
            (freelancer1, project4, date.today() - timedelta(days=25), Decimal('12.0'), 'Data migration scripts', 'APPROVED'),
            (freelancer1, project4, date.today() - timedelta(days=20), Decimal('8.0'), 'Testing and validation', 'APPROVED'),
            (freelancer1, project4, date.today() - timedelta(days=15), Decimal('6.0'), 'Performance optimization', 'APPROVED'),
        ]

        entries_created = 0
        for user, project, entry_date, hours, description, status in time_entries_data:
            entry, created = TimeEntry.objects.get_or_create(
                user=user,
                project=project,
                date=entry_date,
                description=description,
                defaults={
                    'hours': hours,
                    'hourly_rate': user.hourly_rate,
                    'status': status,
                }
            )
            if created:
                # If approved, set approval details
                if status == 'APPROVED':
                    entry.approved_by = team_lead
                    entry.approved_at = timezone.now() - timedelta(days=(date.today() - entry_date).days - 1)
                    entry.save()
                entries_created += 1

        self.stdout.write(self.style.SUCCESS(f'  ✓ {entries_created} time entries created'))

        # Create Comments
        self.stdout.write('Creating comments...')

        # Get some entries to comment on
        submitted_entries = TimeEntry.objects.filter(status='SUBMITTED')[:2]
        approved_entries = TimeEntry.objects.filter(status='APPROVED')[:2]

        comments_created = 0
        for entry in submitted_entries:
            comment, created = Comment.objects.get_or_create(
                time_entry=entry,
                created_by=team_lead,
                defaults={
                    'content': 'Great work! Looks good for approval.',
                }
            )
            if created:
                comments_created += 1

        for entry in approved_entries:
            comment, created = Comment.objects.get_or_create(
                time_entry=entry,
                created_by=team_lead,
                defaults={
                    'content': 'Excellent progress on this task!',
                }
            )
            if created:
                comments_created += 1

        self.stdout.write(self.style.SUCCESS(f'  ✓ {comments_created} comments created'))

        # Summary
        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS('=' * 50))
        self.stdout.write(self.style.SUCCESS('Data seeding completed successfully!'))
        self.stdout.write(self.style.SUCCESS('=' * 50))
        self.stdout.write('')
        self.stdout.write(self.style.WARNING('Test User Credentials:'))
        self.stdout.write('  Admin      : admin / admin123')
        self.stdout.write('  Team Lead  : john_lead / lead123')
        self.stdout.write('  Freelancer : sarah_dev / free123')
        self.stdout.write('  Freelancer : mike_designer / free123')
        self.stdout.write('')
        self.stdout.write('Summary:')
        self.stdout.write(f'  Users: {User.objects.count()}')
        self.stdout.write(f'  Clients: {Client.objects.count()}')
        self.stdout.write(f'  Projects: {Project.objects.count()}')
        self.stdout.write(f'  Time Entries: {TimeEntry.objects.count()}')
        self.stdout.write(f'  Comments: {Comment.objects.count()}')
        self.stdout.write('')
