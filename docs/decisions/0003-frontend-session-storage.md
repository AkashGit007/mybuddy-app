# 0003: Where the frontend keeps the sign-in token

Status: accepted for early development, to be revisited before launch

## Decision
The access token returned by `/auth/login` is kept in the browser's `localStorage`
and sent as `Authorization: Bearer <token>`. Pages that need it are client components
that redirect to `/login` when no valid token exists.

## Why
It is the simplest approach that works with a separate backend and needs no extra
server code in Next.js, which keeps Phase 3 small and testable.

## Trade-off
Any script injected into the page (XSS) could read the token. For production, move to
an `httpOnly` cookie set by the backend or a Next.js route handler, add refresh
tokens, and add a strict Content-Security-Policy.

## Consequence
Signing out only clears the token in this browser. Tokens expire after
`JWT_EXPIRE_MINUTES` (default 24 hours) and cannot be revoked earlier yet.
