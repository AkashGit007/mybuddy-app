# 0002: Authentication and workspace isolation

Status: accepted

## Decision
- Email and password sign-up. Passwords are hashed with scrypt (standard library),
  never stored or logged in plain text.
- Login returns a signed JWT (HS256) sent as `Authorization: Bearer <token>`.
  The signing secret comes from `JWT_SECRET` and must be at least 32 characters.
- Every user belongs to one or more workspaces through `memberships`.
- Every workspace-scoped table carries `workspace_id`, and every route for such data
  is nested under `/workspaces/{workspace_id}/...` and depends on `get_membership`.
- A non-member gets 404, not 403, so workspace existence is not revealed.
- Schema changes go through Alembic migrations. A test fails if models and migrations drift.

## Rule for future modules
Never query workspace data without filtering by the workspace from `get_membership`.
Add an isolation test (user B cannot read or write user A's data) for each new resource.

## Later
Refresh tokens, email verification, password reset, and roles beyond `owner`.
