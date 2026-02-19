# Freelancer Workflow Tracker - Testing Plan

## Scope
This plan maps tests to each implementation phase. It covers manual checks, automated tests, and verification data to ensure the system is reliable across roles, workflows, and devices.

## Test Environments
- Local dev: SQLite, DEBUG=True
- Staging-like: PostgreSQL (if available), DEBUG=False, collected static files
- Browsers: Chrome, Edge, Firefox (latest)
- Devices: Desktop (1920px, 1366px), Tablet (768px), Mobile (375px)

## Phase 1: Project Setup and Authentication

### Objectives
- Validate project setup, settings, and authentication flows
- Confirm custom user model and role handling

### Test Data
- Users: admin1 (ADMIN), lead1 (TEAM_LEAD), free1 (FREELANCER)
- Password policy: valid and invalid samples

### Automated Tests (Django TestCase)
- User model creation and role choices
- Login and logout success/failure
- Profile view requires authentication
- Role-based redirects (if implemented)

### Manual Tests
- Login with valid credentials
- Login with invalid credentials
- Logout and verify session cleared
- Profile view shows correct user data

### Acceptance Criteria
- Custom user model migrates successfully
- Auth routes work without errors
- Role values persist and display correctly

## Phase 2: Core Models and Admin

### Objectives
- Validate models, admin registration, and calculated fields

### Test Data
- Client: Acme Corp
- Project: Website Redesign, budget 120 hours, 15000 amount
- TimeEntry: 2.5 hours at rate 60

### Automated Tests
- Model field validations (required, optional, defaults)
- Budget calculations (used, remaining)
- TimeEntry billable_amount calculation
- Admin list display and search fields (if defined)

### Manual Tests
- Create and edit Client in admin
- Create Project and assign freelancers in admin
- Create TimeEntry and verify billable_amount

### Acceptance Criteria
- All models migrate and save correctly
- Calculated fields return expected values
- Admin pages display without errors

## Phase 3: Client and Project Management

### Objectives
- Validate CRUD operations, permissions, and UI

### Test Data
- Two clients, three projects, mixed statuses

### Automated Tests
- Client list access by admin only
- Project list filtering by assigned users
- Soft delete behavior (is_active toggle)
- Form validation errors for required fields

### Manual Tests
- Admin creates/updates/deactivates clients
- Team lead edits project (if allowed)
- Freelancer sees only assigned projects
- Project detail shows budget overview

### Acceptance Criteria
- Role-based access enforced
- Forms show validation feedback
- Project views show correct data

## Phase 4: Time Entry and Tracking

### Objectives
- Validate time entry lifecycle and approval workflow

### Test Data
- Entries: DRAFT, SUBMITTED, APPROVED, REJECTED
- Projects with assigned freelancers

### Automated Tests
- Create/edit/delete only in DRAFT
- Submit changes status to SUBMITTED
- Approval updates approved_by and approved_at
- Rejection sets status and stores comment

### Manual Tests
- Freelancer creates time entry for assigned project
- Submit entry and verify visibility to team lead
- Team lead approves and rejects entries
- Check totals and status badges

### Acceptance Criteria
- Draft-only edits enforced
- Approval flow updates status and metadata
- Permissions prevent unauthorized access

## Phase 5: Reporting and Export

### Objectives
- Validate report accuracy and exports

### Test Data
- Multiple entries across dates, users, projects

### Automated Tests
- Report filters by date, user, project, client
- Aggregation totals for hours and amounts
- Excel export generates file with correct rows

### Manual Tests
- Generate time summary report with filters
- Download Excel and open file for verification
- Generate PDF invoice (if enabled) and inspect layout

### Acceptance Criteria
- Reports show correct filtered data
- Export files open without errors
- Totals match underlying entries

## Phase 6: Role-Based Permissions and Security

### Objectives
- Validate access control and security settings

### Test Data
- Users across roles, direct URL attempts

### Automated Tests
- Permission mixins block unauthorized roles
- Querysets restricted by role
- CSRF protection on forms

### Manual Tests
- Freelancer blocked from client creation
- Team lead blocked from user management
- Direct URL access returns 403 or redirects

### Acceptance Criteria
- No role can access disallowed features
- Security settings enforce protection

## Phase 7: UI/UX Refinement

### Objectives
- Validate responsive layout and UX behaviors

### Manual Tests
- Navbar collapses on mobile
- Tables become horizontally scrollable
- Forms show validation states
- Message banners for success/error

### Acceptance Criteria
- UI usable on all target screen sizes
- No layout breaks in common browsers

## Phase 8: Testing and Deployment Prep

### Objectives
- Validate end-to-end workflows and production readiness

### Automated Tests
- Smoke test suite for main workflows
- Optional CI pipeline run (if available)

### Manual Tests
- Full workflow per role:
  - Freelancer: create and submit time entry
  - Team lead: approve team entries
  - Admin: manage clients/projects, run reports
- Production settings check (DEBUG=False, ALLOWED_HOSTS set)
- Static files collection check

### Acceptance Criteria
- All critical workflows pass
- Deployment settings verified
- No high-severity issues

## Regression Checklist (Run Each Release)
- Authentication and login/logout
- Role-based menu visibility
- Client and project CRUD
- Time entry create/submit/approve
- Report filters and exports
- Responsive layout checks

## Test Artifacts
- Test data seed script (optional)
- Screenshots for UI verification
- Exported sample reports for baseline comparison
