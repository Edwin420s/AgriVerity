# Security Architecture & Threat Model (OWASP ASVS Aligned)

## 1. Application Security Controls

- **Authentication**: Salted PBKDF2-HMAC-SHA256 password hashing (200,000 iterations) and RFC 7519 HS256 JWT access tokens with JTI revocation on logout (`POST /api/auth/logout`). Set `AUTH_ENABLED=true` and strong `JWT_SECRET` in production.
- **Authorisation (RBAC + Tenant Boundaries)**: 7 explicit roles (`viewer`, `field_officer`, `analyst`, `project_manager`, `funder`, `reviewer`, `admin`) enforced via FastAPI dependencies (`require_roles`, `enforce_tenant_access`).
- **Verifier Independence**: Blocks self-verification (`reviewer == requested_by`) and same-organisation approval (`reviewer_org == requested_by_org`) in both backend API and Soroban smart contract.
- **Idempotency**: Financial and measurement endpoints honor the `Idempotency-Key` HTTP header backed by the `idempotency` table to eliminate duplicate disbursements on retries.
- **HTTP Hardening**: `SecurityAndRateLimitMiddleware` enforces `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, strict `Content-Security-Policy`, and per-client sliding-window rate limits (`429`).
- **Key Hygiene**: `stellar_wallets` enforces StrKey validation (`^[GC][A-Z2-7]{55}$`) and rejects any `S...` secret key. Secret keys are NEVER stored in the application database or repository.

## 2. Soroban Smart-Contract Threat Model

| Threat | Mitigation Implemented in Contracts |
|---|---|
| Unauthorised state mutation | `require_auth()` enforced on admin, funder, verifier, contributor, and approver addresses on every write entrypoint. |
| Double milestone release | Checks-effects-interactions pattern sets `milestone.released = true` before SAC transfer; repeat calls return `MilestoneAlreadyReleased`. |
| Unverified or disputed RBF payout | Cross-contract call to `EvidenceVerificationRegistry::get_verification` verifies `!disputed && decision == Approved`. |
| Duplicate multi-party vote | `milestone.approvals.contains(&approver)` returns `AlreadyApprovedBySigner`. |
| Self-verified fraudulent claim | `commitment.submitter == verifier` returns `SelfVerificationForbidden`. |
| Revoked verifier signing | `is_authorized_verifier` checks `rec.active` before accepting attestations. |
| Double cooperative refund | `DataKey::Refunded(agreement_id, contributor)` flag blocks duplicate claims (`AlreadyRefunded`). |
| Integer overflow / underflow | `overflow-checks = true` in release profile + explicit `checked_add`/`checked_sub`/`checked_mul`. |
| Ledger archival / TTL expiry | `extend_ttl` invoked on instance and persistent entries on every write. |
| Critical vulnerability / exploit | Emergency `set_paused(true)` circuit breaker halts mutations immediately. |
