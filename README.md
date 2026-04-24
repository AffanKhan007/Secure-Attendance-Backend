# Klocky

Klocky is a secure, backend-first employee attendance management system built as a modular monolith with FastAPI, PostgreSQL, Redis, SQLAlchemy, and Alembic.

It is designed to handle:

- employee attendance and break tracking
- departments, teams, and shift assignment
- leave, overtime, and attendance correction workflows
- manager approvals
- reporting, auditability, and session security

The project is API-first, which means the backend contains the core domain and security logic, while remaining ready for a future web or mobile frontend.

## Highlights

- Attendance modeled as events, sessions, and daily summaries
- Role-based and permission-based access control
- Team-scoped manager approvals
- Admin MFA with TOTP
- Short-lived JWT access tokens
- Server-side refresh sessions with rotation and reuse detection
- Redis-backed rate limiting on sensitive endpoints
- Audit logs and security event tracking
- Clear modular structure with service and repository layers

## Core Features

### Attendance

- Clock in
- Clock out
- Break start
- Break end
- Daily attendance summary generation
- Attendance status calculation:
  - present
  - late
  - absent
  - half_day
  - holiday
  - weekend
  - on_leave

### Workforce Structure

- Departments
- Teams
- Team membership
- Shift creation and assignment
- Attendance policy management
- Holiday calendar management

### Approval Workflows

- Attendance corrections
- Leave requests
- Overtime requests
- Manager review and approval or rejection

### Security

- Local email/password authentication
- Mandatory MFA for admins
- JWT access tokens
- Opaque refresh tokens backed by database sessions
- Session revoke and logout-all support
- Password reset flow
- Rate limiting for login, MFA, refresh, reset, and reports
- Audit logs and security events

## Architecture

Klocky follows a layered backend architecture:

- API layer:
  FastAPI route handlers under `app/api/v1`
- Service layer:
  business workflows and authorization checks under `app/services`
- Repository layer:
  query and persistence logic under `app/repositories`
- Data layer:
  SQLAlchemy models under `app/db/models`
- Infrastructure layer:
  PostgreSQL, Redis, Docker Compose, Uvicorn
- Cross-cutting concerns:
  middleware, logging, rate limiting, audit logging, security events

This structure keeps the codebase maintainable while allowing the system to stay a single deployable application.

## Domain Model

Important entities in the system include:

- `users`
- `employee_profiles`
- `roles`
- `permissions`
- `user_roles`
- `departments`
- `teams`
- `team_members`
- `shifts`
- `shift_assignments`
- `attendance_policies`
- `attendance_events`
- `attendance_sessions`
- `attendance_daily_summaries`
- `attendance_corrections`
- `leave_types`
- `leave_requests`
- `holidays`
- `overtime_requests`
- `refresh_sessions`
- `password_reset_tokens`
- `user_mfa_methods`
- `mfa_challenges`
- `audit_logs`
- `security_events`
- `auth_providers`
- `user_identities`

## Attendance Workflow

The attendance engine is centered around multiple connected records instead of raw timestamps alone.

1. An employee logs in.
2. The employee clocks in.
3. The system creates:
   - an attendance event
   - an attendance session
4. The employee may start and end a break.
5. The employee clocks out.
6. The session is closed and another event is stored.
7. The system recomputes the daily summary.
8. The summary determines:
   - worked seconds
   - overtime seconds
   - attendance status
9. If needed, the employee can request:
   - an attendance correction
   - leave
   - overtime approval
10. A manager reviews requests for members of managed teams.

Attendance status is calculated using:

- assigned shift
- grace period
- overtime threshold
- organization attendance policy
- weekends
- holidays
- approved leave

## Roles

### Admin

Admins can:

- create and manage users
- assign roles
- activate or deactivate accounts
- manage departments and teams
- assign managers and team members
- create shifts and shift assignments
- manage attendance policies
- manage holidays
- view all attendance data
- access reports
- read audit logs and security events
- revoke sessions

Admins are security-sensitive users and are required to use MFA.

### Manager

Managers can:

- use self attendance actions
- view attendance for managed team members
- review team leave requests
- review team overtime requests
- review team attendance corrections
- approve or reject team requests

Manager authority is team-scoped, not organization-wide.

### Employee

Employees can:

- log in
- view their own attendance
- clock in and clock out
- start and end breaks
- request leave
- request overtime
- request attendance corrections
- view their own request history

Employees cannot access other employees' attendance data or approve requests.

## API Surface

Main API sections:

- `auth`
- `mfa`
- `identity-providers`
- `users`
- `departments`
- `teams`
- `shifts`
- `policies`
- `holidays`
- `attendance`
- `corrections`
- `leaves`
- `overtime`
- `reports`
- `audit`

Swagger UI is available at:

- [http://localhost:8000/docs](http://localhost:8000/docs)

Health endpoint:

- [http://localhost:8000/healthz](http://localhost:8000/healthz)

## Security Design

Security is one of the core strengths of this project.

### Authentication

- Local email/password authentication is implemented
- Passwords are hashed using Argon2id
- OIDC and SAML provider abstractions exist for future expansion

### MFA

- TOTP-based MFA is supported
- Admin users are required to use MFA
- MFA setup and verification use separate flows
- MFA secrets are encrypted before storage

### Token and Session Security

- Short-lived JWT access tokens are used for API access
- Opaque refresh tokens are used for session continuation
- Only refresh token hashes are stored in the database
- Refresh tokens are rotated on use
- Refresh token reuse is detected
- Sessions can be revoked individually or in bulk

### Authorization

Authorization is enforced through:

- roles
- permissions
- team ownership checks
- deny-by-default access

Examples of default permissions:

- `attendance.read_self`
- `attendance.read_team`
- `attendance.read_all`
- `attendance.clock`
- `attendance.correct_self`
- `leave.apply_self`
- `leave.approve_team`
- `overtime.request_self`
- `overtime.approve_team`
- `user.manage`
- `shift.manage`
- `holiday.manage`
- `policy.manage`
- `report.export`
- `audit.read`
- `session.revoke`

### Rate Limiting

Redis-backed rate limiting protects:

- login
- MFA verification
- refresh
- forgot password
- reset password
- report export

### Auditability

The system stores:

- business audit logs
- security events

This improves traceability, accountability, and investigation capability.

## Technology Stack

- Python 3.12
- FastAPI
- PostgreSQL
- Redis
- SQLAlchemy 2.x
- Alembic
- PyJWT
- pwdlib with Argon2id
- pyotp
- cryptography
- Pydantic
- Docker
- Docker Compose
- Pytest
- Ruff

## Project Structure

```text
app/
  api/
    deps.py
    router.py
    v1/
  core/
  db/
    models/
    bootstrap.py
    session.py
  middleware/
  repositories/
  schemas/
  services/
  tests/
alembic/
compose.yaml
Dockerfile
pyproject.toml
README.md
```

## Local Development

### 1. Clone the repository

```bash
git clone <your-repository-url>
cd Klocky
```

### 2. Create environment file

Copy `.env.example` to `.env`.

Example values:

```env
APP_ENV=development
DEBUG=true
APP_NAME=Klocky API
API_V1_PREFIX=/api/v1
DATABASE_URL=postgresql+psycopg://postgres:postgres@postgres:5432/klocky
REDIS_URL=redis://redis:6379/0
SECRET_KEY=change-me-super-secret-key-32-bytes
ACCESS_TOKEN_TTL_MINUTES=15
PREAUTH_TOKEN_TTL_MINUTES=10
REFRESH_TOKEN_TTL_DAYS=14
PASSWORD_RESET_TTL_MINUTES=30
MFA_CHALLENGE_TTL_MINUTES=5
RATE_LIMIT_WINDOW_SECONDS=60
RATE_LIMIT_LOGIN=5
RATE_LIMIT_MFA=5
RATE_LIMIT_REFRESH=10
RATE_LIMIT_PASSWORD_RESET=5
RATE_LIMIT_REPORT_EXPORT=10
DEFAULT_TIMEZONE=UTC
FIRST_SUPERUSER_EMAIL=admin@klocky.local
FIRST_SUPERUSER_PASSWORD=ChangeMe123!
FIRST_SUPERUSER_EMPLOYEE_CODE=ADM-001
LOG_LEVEL=INFO
```

### 3. Start services

```bash
docker compose up --build
```

### 4. Run migrations

```bash
docker compose run --rm app alembic upgrade head
```

### 5. Access the API

- API docs: [http://localhost:8000/docs](http://localhost:8000/docs)
- Health: [http://localhost:8000/healthz](http://localhost:8000/healthz)

### 6. Run the app locally without Docker if preferred

```bash
uvicorn app.main:app --reload
```

## Default Seed Data

On startup, the app attempts to seed reference data, including:

- auth providers:
  - `local`
  - `oidc`
  - `saml`
- default permissions
- default roles:
  - `admin`
  - `manager`
  - `employee`
- default organization
- default attendance policy
- default leave types:
  - annual
  - sick
  - unpaid
- default admin user

Default admin credentials:

- email: `admin@klocky.local`
- password: `ChangeMe123!`

## Testing

Run the test suite with:

```bash
pytest
```

The project includes tests for:

- authentication and MFA
- refresh token rotation and reuse detection
- user management
- attendance workflows
- leave and overtime workflows
- access control restrictions
- password reset session revocation

## Example Test Cases

### Authentication

- Valid admin login should require MFA enrollment or verification
- Invalid password should fail authentication
- Refreshing with a valid refresh token should issue new tokens
- Reusing a rotated refresh token should fail

### Attendance

- Clock in should open a session
- Break start and break end should update break duration
- Clock out without an open session should fail
- Valid attendance flow should generate a correct daily summary

### Authorization

- Employees should access only self attendance data
- Managers should access only team requests and attendance
- Admins should access reporting, logs, and management features

### Workflow Validation

- Employees should be able to submit leave, overtime, and correction requests
- Managers should be able to approve or reject pending team requests
- Finalized requests should not be reviewable again

## Current Limitations

- OIDC and SAML are placeholder integrations and not fully implemented
- Password reset delivery is not wired to real email transport
- Some predictable database failures can still be improved into cleaner API responses
- Pagination and filtering for logs and reports can be expanded
- Browser-mode protections such as CSRF and hardened cookies are intentionally deferred until a frontend exists

## Future Improvements

- Full OIDC and SAML implementation
- Notification and email delivery support
- Better exception-to-HTTP mapping
- Pagination and filtering across reporting and logs
- Stronger production-grade secret management
- Browser transport mode with CSRF and secure cookies
- Monitoring, metrics, and deployment hardening

## Why This Project Matters

Klocky demonstrates more than CRUD functionality. It shows:

- backend architecture with clear layering
- realistic attendance domain modeling
- secure authentication and MFA
- robust session lifecycle management
- approval workflows with scoped access control
- auditability and security observability

It is a strong backend engineering project because it combines business workflows with modern security design.
