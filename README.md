# 🕒 Autotask Tracker

A comprehensive Django-based freelancer workflow tracking application for managing clients, projects, time entries, and billing with role-based permissions and team collaboration features.

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![Django](https://img.shields.io/badge/Django-5.0+-green.svg)
![Bootstrap](https://img.shields.io/badge/Bootstrap-5.3-purple.svg)
![License](https://img.shields.io/badge/License-Internal-red.svg)

## ✨ Features

### Core Features
- 🔐 **Multi-user Authentication** - Role-based access control (Admin, Team Lead, Freelancer)
- ⏱️ **Time Entry Tracking** - Submit and approve time entries with hourly rates
- 📊 **Project Management** - Track projects with budget monitoring and variance analysis
- 👥 **Client Management** - Manage client information and contacts
- 📈 **Reporting & Export** - Generate reports and export to Excel
- 📱 **Responsive Design** - Bootstrap 5 minimalistic, mobile-friendly interface

### Advanced Features
- 🎯 **Team Overview Dashboard** - Real-time team activity tracking
- 💬 **Comments & Feedback** - Commenting system for time entries and projects
- ✅ **Approval Workflow** - Multi-level approval process (Draft → Submitted → Approved/Rejected)
- 🔒 **Row-level Permissions** - Fine-grained access control based on user roles
- 📉 **Budget Tracking** - Real-time budget vs. actual tracking with progress indicators
- 🎨 **Custom Error Pages** - User-friendly 404/500 error pages

## 🛠️ Technology Stack

- **Backend**: Django 5.0+
- **Frontend**: Bootstrap 5.3, JavaScript (ES6+)
- **Database**: SQLite (development), PostgreSQL (production)
- **Python**: 3.10+
- **Export**: OpenPyXL (Excel), ReportLab (PDF)
- **Server**: Gunicorn + Whitenoise

## 📋 Prerequisites

- Python 3.10 or higher
- pip package manager
- PostgreSQL (for production deployment)
- Virtual environment (recommended)

## 🚀 Quick Start

### 1. Setup Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Environment

```bash
# Copy example environment file
copy .env.example .env  # Windows
cp .env.example .env    # Linux/Mac

# Edit .env and update:
# - SECRET_KEY (generate a new one for production)
# - DEBUG (set to False for production)
# - ALLOWED_HOSTS (add your domain)
# - DATABASE_URL (for PostgreSQL in production)
```

### 4. Run Migrations

```bash
python manage.py migrate
```

### 5. Create Superuser

```bash
python manage.py createsuperuser
# Follow the prompts to create an admin user
```

### 6. Load Sample Data (Optional)

```bash
python manage.py seed_data
```

### 7. Collect Static Files

```bash
python manage.py collectstatic --noinput
```

### 8. Run Development Server

```bash
python manage.py runserver
```

### 9. Access the Application

- **Main Application**: http://127.0.0.1:8000
- **Admin Panel**: http://127.0.0.1:8000/admin
- **Dashboard**: http://127.0.0.1:8000/ (after login)

## 📁 Project Structure

```
autotask_tracker/
├── apps/
│   ├── accounts/          # User authentication, roles, permissions
│   │   ├── models.py      # Custom User model
│   │   ├── views.py       # Login, logout, profile
│   │   ├── mixins.py      # Permission mixins
│   │   └── decorators.py  # Permission decorators
│   ├── clients/           # Client management CRUD
│   ├── projects/          # Project management with budgets
│   ├── timetracker/       # Time entry tracking & approval
│   │   ├── models.py      # TimeEntry, Comment models
│   │   └── views.py       # Dashboard, CRUD, approval views
│   └── reports/           # Reporting & Excel export
│       ├── views.py       # Report generation
│       └── utils.py       # Excel export utilities
├── config/                # Django project settings
│   ├── settings.py        # Main settings
│   ├── urls.py            # URL routing
│   └── wsgi.py            # WSGI configuration
├── static/                # Static assets
│   ├── css/
│   │   └── custom.css     # Custom styles
│   └── js/
│       └── main.js        # JavaScript utilities
├── templates/             # HTML templates
│   ├── base.html          # Base template
│   ├── navbar.html        # Navigation
│   ├── 404.html           # Custom 404 page
│   └── 500.html           # Custom 500 page
├── manage.py
├── requirements.txt       # Python dependencies
├── .env.example           # Environment variables template
├── .gitignore
└── README.md
```

## 👤 User Roles & Permissions

### 🔵 Freelancer
- Create and edit **own** time entries (DRAFT status)
- Submit time entries for approval
- View assigned projects and remaining budgets
- Access personal time reports
- View comments on their entries

### 🟡 Team Lead
- **All Freelancer capabilities**
- Approve/reject time entries from **team members**
- Add comments and feedback on time entries
- View and edit projects (admin-created)
- View team activity reports
- Assign team members to projects

### 🔴 Admin
- **All Team Lead capabilities**
- Full CRUD for Clients, Projects, and Users
- Approve **any** time entry (override)
- Manage user roles and hourly rates
- Access system-wide reports and analytics
- Export data to Excel
- Generate PDF invoices

## 📊 Feature Status

| Phase | Description | Status |
|-------|-------------|--------|
| **Phase 1** | Project Setup & Authentication | ✅ Complete |
| **Phase 2** | Core Models & Admin | ✅ Complete |
| **Phase 3** | Client & Project Management | ✅ Complete |
| **Phase 4** | Time Entry & Tracking | ✅ Complete |
| **Phase 5** | Reporting & Export | ✅ Complete |
| **Phase 6** | Permissions & Security | ✅ Complete |
| **Phase 7** | UI/UX Refinement | ✅ Complete |
| **Phase 8** | Testing & Deployment | 🔄 In Progress |

## 🎯 Usage Guide

### Creating Users

1. Log in as **Admin**
2. Navigate to **Admin Panel** → **Accounts** → **Users**
3. Click **"Add User+"**
4. Fill in:
   - Username & password
   - First/Last name
   - Role (Admin/Team Lead/Freelancer)
   - Hourly rate
   - Team lead assignment (for Freelancers)

### Tracking Time

1. Go to **Dashboard** or **Time Entries**
2. Click **"New Time Entry"**
3. Select project, enter hours, and add description
4. Save as **DRAFT** or **Submit for Approval**
5. Edit/delete entries while in DRAFT status

### Approval Workflow

1. Team Leads/Admins see **pending approvals** on Dashboard
2. Navigate to **Approvals** tab
3. Review time entry details and comments
4. **Approve** ✅ or **Reject** ❌ entries
5. Add optional feedback comments

### Generating Reports

1. Go to **Reports** menu
2. Choose report type:
   - **Time Summary** - Filter by date, user, project
   - **Project Budget** - Budget vs. actual analysis
   - **User Activity** - Hours and productivity metrics
3. Apply filters and click **"Export to Excel"**

## 🚢 Production Deployment

### Environment Configuration

Update `.env` file for production:

```bash
# Security
SECRET_KEY=<generate-50-char-random-string>
DEBUG=False
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com

# Database
DATABASE_URL=postgresql://user:password@localhost:5432/autotask_tracker

# HTTPS Security
SECURE_SSL_REDIRECT=True
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
SECURE_HSTS_SECONDS=31536000
```

### PostgreSQL Setup

```bash
# Create database
createdb autotask_tracker

# Update DATABASE_URL in .env
DATABASE_URL=postgresql://username:password@localhost:5432/autotask_tracker

# Run migrations
python manage.py migrate
```

### Collect Static Files

```bash
python manage.py collectstatic --noinput
```

### Run with Gunicorn

```bash
gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 3
```

### Nginx Configuration (Example)

```nginx
server {
    listen 80;
    server_name yourdomain.com;

    location /static/ {
        alias /path/to/autotask_tracker/static_root/;
    }

    location /media/ {
        alias /path/to/autotask_tracker/media/;
    }

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

## 🧪 Testing

```bash
# Run all tests
python manage.py test

# Run specific app tests
python manage.py test apps.timetracker

# Check code coverage
coverage run --source='.' manage.py test
coverage report
```

## 🐛 Troubleshooting

### Database Issues
```bash
# Reset database (development only!)
python manage.py flush
python manage.py migrate
python manage.py createsuperuser
```

### Static Files Not Loading
```bash
python manage.py collectstatic --clear --noinput
```

### Permission Denied Errors
- Ensure your user has the correct role assigned
- Check that view permissions match user role requirements
- Verify team lead assignments for freelancers

## 📝 License

Internal use only. All rights reserved.

## 🤝 Support

For technical support, bug reports, or feature requests:
- Contact your system administrator
- Email: support@autotasktracker.com

---

**Built with ❤️ using Django & Bootstrap | Autotask Tracker © 2026**
