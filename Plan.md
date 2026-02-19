# Freelancer Workflow Tracker Web Application - Implementation Plan

## Context
The team currently uses an Excel file (tracker.xlsx) to track client workflow for a team of 4 freelancers. The tracker is used for:
- Tracking daily work (time entries with hours, tasks, projects)
- Billing clients based on hourly rates and budgets
- Monitoring project progress and budget utilization

This plan also supports presenting a freelancer profile and team overview for client trust and transparency.

This web application will replace the Excel tracker with a Django-based system featuring:
- Multi-user authentication with role-based access (Admin, Team Lead, Freelancer)
- Project and client management with budget tracking
- Time entry tracking with hourly rates
- Basic reporting and Excel export capabilities
- Responsive, minimalistic Bootstrap UI

## Technology Stack
- **Backend**: Python Django (latest stable version)
- **Frontend**: Bootstrap 5 (responsive, minimalistic design)
- **Database**: SQLite (development), PostgreSQL (production-ready)
- **Authentication**: Django built-in auth system with custom user roles
- **Export**: openpyxl (Excel), ReportLab/WeasyPrint (PDF invoices)

## Database Models

### 1. User Model (extends Django's AbstractUser)
- username, email, password (from AbstractUser)
- first_name, last_name
- role: CharField (choices: ADMIN, TEAM_LEAD, FREELANCER)
- hourly_rate: DecimalField (default rate for billing)
- is_active: BooleanField
- team_lead: ForeignKey to User (null=True, for freelancers assigned to team leads)

### 2. Client Model
- name: CharField
- email: EmailField
- phone: CharField (optional)
- company: CharField (optional)
- address: TextField (optional)
- created_by: ForeignKey to User
- created_at: DateTimeField (auto)
- is_active: BooleanField

### 3. Project Model
- name: CharField
- client: ForeignKey to Client
- description: TextField
- start_date: DateField
- end_date: DateField (optional)
- budget_hours: DecimalField (total hours budgeted)
- budget_amount: DecimalField (total $ budgeted)
- status: CharField (choices: ACTIVE, ON_HOLD, COMPLETED, CANCELLED)
- created_by: ForeignKey to User
- created_at: DateTimeField (auto)
- assigned_freelancers: ManyToManyField to User

### 4. TimeEntry Model
- user: ForeignKey to User (the freelancer)
- project: ForeignKey to Project
- date: DateField
- hours: DecimalField
- description: TextField
- hourly_rate: DecimalField (snapshot of rate at time of entry)
- billable_amount: DecimalField (calculated: hours * hourly_rate)
- status: CharField (choices: DRAFT, SUBMITTED, APPROVED, REJECTED)
- created_at: DateTimeField (auto)
- updated_at: DateTimeField (auto)
- approved_by: ForeignKey to User (null=True)
- approved_at: DateTimeField (null=True)

### 5. Comment Model
- content: TextField
- created_by: ForeignKey to User
- created_at: DateTimeField (auto)
- time_entry: ForeignKey to TimeEntry (null=True)
- project: ForeignKey to Project (null=True)
- content_note: TextField (general comment/note)

## Core Features by Role

### Freelancer Role
- Dashboard: Team overview showing team activity, assigned projects, pending entries
- Time Entry: Create/edit/delete their own time entries (DRAFT status)
- Submit time entries for approval
- View assigned projects and remaining budgets
- View comments/feedback on their time entries
- Personal time reports (daily, weekly, monthly)
- Team members page (read-only list of the current project team)

### Team Lead Role
- All Freelancer capabilities
- View/approve/reject time entries from their team members
- Add comments/feedback when approving/rejecting time entries
- Assign team members to projects
- Add notes to projects (internal team notes)
- Team reports (time summaries for their team)
- Cannot manage clients or global settings
- Maintain team member profiles (photo, role, skills, short bio)

### Admin Role
- All Team Lead capabilities
- Full CRUD for Clients, Projects, Users
- Assign team leads and freelancers
- Approve all time entries (override)
- Global reports (all users, all projects, all clients)
- Export to Excel (time entries, project summaries, client reports)
- Generate PDF invoices from approved time entries
- Manage user roles and hourly rates
- System-wide budget tracking and analytics
- Curate public-facing team member profiles for client visibility

## Application Structure

```
autotask_tracker/
├── manage.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── config/                      # Django project settings
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── apps/
│   ├── accounts/                # User authentication & profiles
│   │   ├── models.py           # Custom User model
│   │   ├── views.py            # Login, logout, profile views
│   │   ├── forms.py            # User forms
│   │   ├── urls.py
│   │   └── templates/
│   │       └── accounts/
│   │           ├── login.html
│   │           ├── profile.html
│   │           └── user_list.html (admin only)
│   ├── clients/                 # Client management
│   │   ├── models.py           # Client model
│   │   ├── views.py            # CRUD views
│   │   ├── forms.py
│   │   ├── urls.py
│   │   └── templates/
│   │       └── clients/
│   │           ├── client_list.html
│   │           ├── client_form.html
│   │           └── client_detail.html
│   ├── projects/                # Project management
│   │   ├── models.py           # Project model
│   │   ├── views.py            # CRUD, assignment views
│   │   ├── forms.py
│   │   ├── urls.py
│   │   └── templates/
│   │       └── projects/
│   │           ├── project_list.html
│   │           ├── project_form.html
│   │           ├── project_detail.html
│   │           └── project_budget.html
│   ├── timetracker/             # Time entry tracking
│   │   ├── models.py           # TimeEntry model
│   │   ├── views.py            # CRUD, approval views
│   │   ├── forms.py
│   │   ├── urls.py
│   │   └── templates/
│   │       └── timetracker/
│   │           ├── timeentry_list.html
│   │           ├── timeentry_form.html
│   │           ├── timeentry_approval.html
│   │           └── dashboard.html
│   └── reports/                 # Reporting & exports
│       ├── views.py            # Report generation, Excel export
│       ├── urls.py
│       ├── utils.py            # Excel export utilities
│       └── templates/
│           └── reports/
│               ├── time_summary.html
│               ├── project_summary.html
│               └── budget_report.html
├── static/
│   ├── css/
│   │   └── custom.css          # Minimalistic custom styles
│   ├── js/
│   │   └── main.js             # JavaScript for interactivity
│   └── img/
└── templates/
    ├── base.html               # Base template with Bootstrap
    ├── navbar.html             # Navigation component
    └── home.html               # Landing/dashboard
```

## Implementation Steps

### Phase 1: Project Setup & Authentication
1. Initialize Django project: `django-admin startproject config .`
2. Create apps: accounts, clients, projects, timetracker, reports
3. Install dependencies:
   - Django (latest stable)
   - python-decouple (environment variables)
   - openpyxl (Excel export)
   - weasyprint or reportlab (PDF invoice generation)
   - django-crispy-forms + crispy-bootstrap5 (form styling)
4. Configure settings.py:
   - Database configuration
   - Static files setup
   - Template directories
   - AUTH_USER_MODEL = 'accounts.User'
   - Crispy forms Bootstrap5
5. Create custom User model in accounts/models.py
6. Implement authentication views:
   - Login (using Django's LoginView)
   - Logout
   - Profile view/edit
7. Create base.html with Bootstrap 5 navbar and responsive layout
8. Apply migrations and create superuser

### Phase 2: Core Models & Admin
1. Create Client model in clients/models.py
2. Create Project model in projects/models.py
3. Create TimeEntry model in timetracker/models.py
4. Create Comment model in timetracker/models.py (for time entry and project comments)
5. Register all models in Django admin with custom admin classes
6. Create model managers for common queries (active projects, pending approvals)
7. Add model methods for calculated fields (budget_used, budget_remaining)
8. Run migrations

### Phase 3: Client & Project Management
1. Implement Client CRUD views (Class-based views):
   - ListView (with search/filter)
   - CreateView
   - UpdateView
   - DetailView
   - Soft delete (is_active flag)
2. Create Client forms with Bootstrap styling
3. Implement Client templates (minimalistic, responsive)
4. Implement Project CRUD views with role-based permissions:
   - ListView (show assigned projects for freelancers)
   - CreateView (admin only)
   - UpdateView (admin/team lead)
   - DetailView (budget overview, time entries, progress)
5. Create Project forms with client selection, freelancer assignment
6. Implement Project templates with budget visualization

### Phase 4: Time Entry & Tracking
1. Implement TimeEntry CRUD views:
   - Dashboard (user's recent entries, pending submissions)
   - ListView (filterable by date range, project, status)
   - CreateView (auto-fill user, date picker, project dropdown)
   - UpdateView (only DRAFT entries)
   - DeleteView (only DRAFT entries)
   - Submit view (change status DRAFT → SUBMITTED)
2. Create TimeEntry forms with:
   - Date picker
   - Project dropdown (filtered by user's assigned projects)
   - Hours input (decimal)
   - Description textarea
   - Auto-calculate billable_amount
3. Implement approval workflow:
   - Approval list view (team leads see their team, admins see all)
   - Approve/Reject actions with optional comment/feedback
   - Bulk approval
4. Implement commenting system:
   - Add comment form on time entry detail view
   - Display comments thread on time entries
   - Add notes to project detail pages
5. Create TimeEntry templates with status badges, action buttons, comments section
6. Add a Team Members page (read-only) showing assigned team by project

### Phase 5: Reporting & Export
1. Implement report views:
   - Time Summary Report (filterable by date range, user, project, client)
   - Project Budget Report (budget vs. actual, variance)
   - User Activity Report (hours by user, billable amounts)
2. Create report templates with:
   - Filter forms (date range, dropdowns)
   - Data tables (Bootstrap styled)
   - Summary cards (total hours, total amount, etc.)
3. Implement export functionality:
   - Excel export: Time entries, project summaries, client billing reports
   - PDF invoice generation: Create professional invoices from approved time entries
   - Invoice template with client info, itemized hours, rates, totals
   - Include project/client branding on PDF invoices
4. Add export buttons to report pages (Excel and PDF options)

### Phase 6: Role-Based Permissions & Security
1. Create permission decorators/mixins:
   - @admin_required
   - @team_lead_required
   - UserPassesTestMixin for view-level permissions
2. Implement access controls:
   - Freelancers: Own time entries, assigned projects (read-only)
   - Team Leads: Own + team's time entries, team project assignments
   - Admins: Full access
3. Add permission checks in templates (show/hide buttons/links)
4. Implement row-level permissions in views (QuerySet filtering)
5. Add CSRF protection, secure password requirements
6. Configure production security settings (DEBUG=False, ALLOWED_HOSTS)

### Phase 7: UI/UX Refinement
1. Design minimalistic color scheme (neutral grays, accent color for actions)
2. Create responsive navbar with role-based menu items
3. Implement team overview dashboard:
   - Team activity widget (who's working on what)
   - Pending approvals counter and quick access
   - Active projects overview with budget status
   - Recent time entries from all team members
4. Add a Team Members view for clients to see who is on their project
4. Add form validation feedback (Bootstrap form-validation classes)
5. Implement responsive tables (Bootstrap table-responsive)
6. Add loading states and success/error messages (Django messages framework)
7. Create custom 404/500 error pages
8. Mobile optimization (test on various screen sizes)

### Phase 8: Testing & Deployment Prep
1. Create requirements.txt with all dependencies
2. Create .env.example for environment variables
3. Write README.md with setup instructions
4. Configure .gitignore (exclude .env, db.sqlite3, __pycache__)
5. Test all user flows:
   - Freelancer: Create/submit time entries
   - Team Lead: Approve team entries
   - Admin: Manage clients/projects, run reports
6. Test responsive design on mobile/tablet/desktop
7. Prepare for deployment:
   - Configure PostgreSQL settings
   - Set up static files collection
   - Configure WSGI/ASGI server (Gunicorn)
   - Prepare deployment guide (Heroku/DigitalOcean/AWS)

## Key Features Summary

### Authentication & Authorization
- Login/logout with Django auth
- Three user roles with hierarchical permissions
- Role-based UI (show/hide features based on role)

### Client Management (Admin only)
- CRUD operations for clients
- Client contact information
- Active/inactive status

### Project Management
- CRUD operations for projects (admin/team lead)
- Budget tracking (hours and dollar amounts)
- Freelancer assignment to projects
- Project status tracking (Active, On Hold, Completed, Cancelled)
- Budget vs. actual variance calculation

### Time Tracking
- Daily time entry with hours and descriptions
- Project association
- Hourly rate tracking (snapshot at entry time)
- Automatic billable amount calculation
- Submission workflow (Draft → Submitted → Approved/Rejected)
- Edit/delete draft entries only

### Approval Workflow
- Team leads approve their team's entries
- Admins can approve any entries
- Add optional comments/feedback when approving or rejecting
- Bulk approval capability
- Approval history tracking

### Comments & Notes
- Comment on time entries (team leads and admins)
- Add internal notes to projects
- View comment history and threads
- Simple, lightweight commenting system

### Reporting & Analytics
- Time summary reports (by date range, user, project, client)
- Project budget reports (budget utilization, variance)
- User activity reports (hours worked, amounts billed)
- Filterable reports (date ranges, users, projects, clients)
- Export to Excel (time entries, summaries, billing reports)
- PDF invoice generation (professional invoices for client billing)

### UI/UX
- Bootstrap 5 responsive design
- Minimalistic, clean interface
- Mobile-friendly (works on phones/tablets)
- Intuitive navigation
- Team overview dashboard (activity, pending approvals, projects)
- Team members view (names, roles, short bios, optional profile links)
- Visual budget indicators (progress bars, status badges)
- Inline commenting on time entries and projects

## Verification & Testing

After implementation, verify the following:

1. **User Authentication**
   - Create users with different roles (admin, team lead, freelancer)
   - Login as each role and verify menu/features visibility
   - Test permission restrictions (freelancer shouldn't access admin features)

2. **Client & Project Management**
   - Admin creates clients and projects
   - Assign freelancers to projects
   - Verify budget fields calculate correctly

3. **Time Entry Workflow**
   - Freelancer creates time entries for assigned projects
   - Submit entries for approval
   - Team lead approves entries
   - Verify billable amounts calculate correctly (hours × hourly_rate)

4. **Budget Tracking**
   - Add multiple time entries to a project
   - Verify project detail shows budget used vs. remaining
   - Test budget variance calculations

5. **Reports & Export**
   - Generate time summary reports with filters
   - Export reports to Excel and verify data
   - Test project budget reports
   - Verify filtering works (date ranges, users, projects)

6. **Responsive Design**
   - Test on desktop browser (1920px, 1366px)
   - Test on tablet (iPad, 768px)
   - Test on mobile (iPhone, 375px)
   - Verify navbar collapses, tables scroll, forms are usable

7. **Role-Based Access**
   - Freelancer cannot access client/project creation
   - Team Lead cannot approve entries from other teams
   - Only Admin can manage users and roles
   - URL direct access blocked for unauthorized roles

## Critical Files

### Models
- `apps/accounts/models.py` - User model with roles
- `apps/clients/models.py` - Client model
- `apps/projects/models.py` - Project model with budgets
- `apps/timetracker/models.py` - TimeEntry model with approval workflow

### Views
- `apps/timetracker/views.py` - Dashboard, time entry CRUD, approval views
- `apps/reports/views.py` - Report generation and Excel export
- `apps/accounts/views.py` - Authentication and user management

### Templates
- `templates/base.html` - Main layout with Bootstrap navbar
- `apps/timetracker/templates/timetracker/dashboard.html` - User dashboard
- `apps/reports/templates/reports/time_summary.html` - Report interface

### Configuration
- `config/settings.py` - Django configuration
- `requirements.txt` - Python dependencies
- `.env.example` - Environment variables template

## Next Steps After Approval

1. Create Django project structure
2. Set up virtual environment and install dependencies
3. Implement models and run migrations
4. Build authentication system
5. Develop CRUD views for clients and projects
6. Implement time tracking and approval workflow
7. Create reporting and export features
8. Apply Bootstrap styling and responsive design
9. Test all features across different roles
10. Prepare deployment documentation
