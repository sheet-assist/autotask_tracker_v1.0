# Client Web App Plan (Django + Bootstrap)

## 1) Goal and scope
- Build a new client-facing web app hosted at https://autotask.solutions.
- Use Django for backend and Bootstrap for UI.
- Reference the current Autotask Tracker project for structure, patterns, and reuse.
- Target a single client role for MVP.
- Include a client-visible team section with a lead freelancer profile and skills.
- Present the freelancer brand and team of 3 for credibility and promotion to clients.

## 2) Core features (MVP)
- Client authentication (login, password reset).
- Self sign-up plus admin-registered accounts.
- Auto-pull client records from the tracker via API calls.
- Admin can send invites to API-pulled clients to set a password and access projects.
- Client profile and company details.
- Project list with status, due dates, priority.
- Time entries and progress summaries.
- Billing views for fixed-price and hourly projects (integration later).
- Basic notifications (email on status changes).
- Team members page visible to clients.
- Public-facing credibility section (lead profile, skills, team roles).
- Services and value summary (clear offerings and outcomes).
- Trust signals (process, communication, delivery standards).

## 3) Data model outline
- Client (name, domain, contact, status).
- Project (client, name, description, status, due_date, priority, billing_type).
- TimeEntry (project, user, start_time, end_time, billable_amount).
- InvoiceSummary (project, period, amount, status).
- TeamMember (name, role, short_bio, skills, photo, profile_link, is_public).
- ProjectTeamMember (project, team_member, display_order).

## 4) UX and pages
- Public landing page with CTA and login.
- Services overview page (what we do, who it helps, outcomes).
- Case snapshot section (short wins, no client names if sensitive).
- Testimonials section with client names and companies.
- Sign-up page (self-service) and admin create user flow.
- Admin invite flow for API-pulled clients (email invite, set password).
- Client dashboard (project summary, recent activity).
- Projects list and detail pages.
- Time tracking summary page.
- Billing summary page (fixed-price and hourly).
- Profile/settings page.
- Team members page (lead profile and assigned team).
- Public credibility page (lead profile, team of 3, services overview).
- Contact and inquiry page (simple form, response SLA).
- Client onboarding page (welcome, setup steps, first login guidance).
- Legal pages (Privacy Policy, Terms).
- Security and data handling page (high-level practices).

## 5) Reference from existing project
- Reuse auth patterns from accounts app.
- Mirror project and timetracker models where applicable.
- Follow existing URL and template structure conventions.
- Keep form validation and permissions consistent.

## 6) Tech setup
- New Django project with apps: accounts, clients, projects, timetracker, billing.
- Bootstrap 5 with a clean, minimal theme.
- Use environment variables for secrets and database config.
- Integrate with tracker APIs for client and project data.
- Seed lead profile skills from profile.md (Excel VBA, Access, Outlook, Word, Google Sheets, AI, Python).
- Seed team member bios and roles for a 3-person team.
- Create reusable content blocks for services, proof points, and team cards.
- Add a simple brand style guide (logo, favicon, colors, typography, spacing).

## 7) Client-facing positioning
- One-sentence value proposition focused on outcomes (speed, clarity, accuracy).
- Services list aligned to skills (automation, reporting, dashboards, integrations).
- Engagement model (fixed price or hourly, clear scope and updates).
- Communication and delivery standards (response time, milestones, review cadence).
- Portfolio and proof (short case snapshots, stack, tools).
- Proof points include testimonials with client names/companies and Upwork stats (jobs, rating, hours, badge).
- Primary CTAs include Request a Quote, Book a Call, and Start a Project.
- Clean default visual system (neutral base, strong accent, consistent typography).

## 8) Client trust and compliance
- Privacy Policy and Terms available from all public pages.
- Security and data handling summary (access control, backups, logging, API keys).
- Clear onboarding steps and response SLA for new clients.

## 9) Deployment plan (autotask.solutions)
- Configure domain and SSL.
- Set up production settings and allowed hosts.
- Use a managed database (Postgres preferred).
- Add CI for tests and deploy.

## 10) Testing checklist
- Auth flows (login, reset, sign-up, admin creation).
- Invite flow for API-pulled clients and password setup.
- Project visibility by client.
- Billing views for fixed and hourly projects.
- API sync reliability for client and project data.
- Responsive UI on desktop and mobile.
- Team members page visibility and data accuracy.

## 11) Phase 2 (post-MVP)
- Add granular permissions and multi-contact access (company-level, project-level, guest-level).
- Add collaboration essentials: in-app comments, @mentions, approval/sign-off workflow, and admin-visible activity/audit trail.
- Add secure file and document workspace (upload/download, sharing, and version-aware handling).
- Build a client support/request center (request forms, request tracking, and lightweight knowledge/help content).
- Add in-app notification center with per-event preference controls (in addition to email).
- Improve discovery and reporting with advanced filters, saved views, and search across projects/time/billing.
- Complete billing experience with statements/receipts and payment integration (Stripe or equivalent).
- Extend tracker API sync to full client/project coverage with reliability monitoring and exports.
