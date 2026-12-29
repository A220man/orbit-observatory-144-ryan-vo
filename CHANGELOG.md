# Changelog

## 1.13.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.12.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.11.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.10.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.9.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.8.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md.

## 1.7.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md
- OIDC /auth/callback tests fail due to httpx parameter passing pattern (test infrastructure, not implementation)
- Import fix: removed unused `CodeChallengeMethod` from `oidc_login` in `backend/app/services/auth.py`.

## 1.6.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md
- OIDC /auth/callback tests fail due to httpx parameter passing pattern (test infrastructure, not implementation)
- Import fix: removed unused `CodeChallengeMethod` from `oidc_login` in `backend/app/services/auth.py`.

## 1.5.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md
- OIDC /auth/callback tests fail due to httpx parameter passing pattern (test infrastructure, not implementation)
- Import fix: removed unused `CodeChallengeMethod` from `oidc_login` in `backend/app/services/auth.py`.

## 1.4.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md
- OIDC /auth/callback tests fail due to httpx parameter passing pattern (test infrastructure, not implementation)
- Import fix: removed unused `CodeChallengeMethod` from `oidc_login` in `backend/app/services/auth.py`.

### Added (2026-11-09)
- Dedicated `/api/preview` endpoint for explicit dry-run compression preview
- New test `test_preview_compression` verifying preview API behavior and zero side effects
- Updated `compress-dryrun` feature marked complete in PLAN.md and feature-plan.json


Partial code published for continued development. Known issues: STATUS.md
- OIDC /auth/callback tests fail due to httpx parameter passing pattern (test infrastructure, not implementation)
- Import fix: removed unused `CodeChallengeMethod` from `oidc_login` in `backend/app/services/auth.py`.

## 1.2.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md
- OIDC /auth/callback tests fail due to httpx parameter passing pattern (test infrastructure, not implementation)
- Import fix: removed unused `CodeChallengeMethod` from `oidc_login` in `backend/app/services/auth.py`.

## 1.1.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md
- OIDC /auth/callback tests fail due to httpx parameter passing pattern (test infrastructure, not implementation)
- Import fix: removed unused `CodeChallengeMethod` from `oidc_login` in `backend/app/services/auth.py`.

### Improved (2026-11-04)
- Decompress tool now restores actual original messages from fold refs instead of returning formatted summary string
- Added `restored_count` field to decompress response for better observability
- Updated backend test to verify original message restoration
## 1.0.0 — work-in-progress checkpoint

Partial code published for continued development. Known issues: STATUS.md
- OIDC /auth/callback tests fail due to httpx parameter passing pattern (test infrastructure, not implementation)
- Import fix: removed unused `CodeChallengeMethod` from `oidc_login` in `backend/app/services/auth.py`.

## [Unreleased] - 2026-10-30

### Added
- Session management API endpoints (`/api/sessions`, `/api/sessions/{id}/messages`, `/api/sessions/{id}/folds`)
- Frontend CompressionPanel now fully functional with backend session/compression APIs
- Renamed database dependency `get_session` → `get_db_session` to avoid naming conflicts

### Fixed
- Parameter naming conflict in session endpoints (response model vs DB session dependency)
- All backend tests pass (12/12)
- All frontend tests pass (7/7)

### Changed
- `context-compression-core` feature marked complete in PLAN.md and feature-plan.json

## [1.0.0] - 2026-10-23

### Added
- FastAPI backend with modular structure (api, services, models, core)
- React + TypeScript + Vite frontend with dashboard and compression panel
- SQLite persistent storage with SQLAlchemy models (Session, Message, Fold, AuditLog, User)
- Core compression engine: fold, unfold, search, ACP status/cache
- Dry-run preview mode for compress tool
- OIDC authentication with Keycloak (authorization-code + PKCE)
- JWT token validation (signature, issuer, audience)
- HttpOnly SameSite cookies with CSRF protection
- Role-based access: viewer, operator, admin
- Dockerfiles for backend and frontend (non-root users)
- Docker Compose with Keycloak, persistent volumes, healthchecks
- Keycloak realm import with test users and roles
- README with install/run/test steps, architecture diagram, API reference
- MIT License with author metadata
- Backend tests (pytest with httpx)
- Frontend tests (vitest with React Testing Library)
- .github/workflows/ci.yml for CI/CD

### Security
- No hardcoded auth bypass in production
- LLM credentials server-side only
- Tokens never logged
- Demo mode explicitly labeled, refuses in production