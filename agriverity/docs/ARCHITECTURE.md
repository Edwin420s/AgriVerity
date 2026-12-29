# AgriVerity System Architecture & Trust Boundaries

## 1. Architecture Style & Baseline

AgriVerity is implemented as a **domain-driven modular monolith** (FastAPI + normalized relational SQLite locally with PostgreSQL-compatible DDL + Offline-First PWA + modular Soroban smart-contract suite + transactional outbox).

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ Experience Layer: Responsive Offline-First Web App (HTML/CSS/JS + SW)        │
│ Public Transparency Portal + 15 Institutional Workspace Modules:             │
│ Overview · Evidence · Losses · Solutions · Projects · Lots · Sensors · Eval  │
│ Verification · Escrow & Finance · Payout Rails · Crops & Sites · AI · Sync   │
│ · Organisation & Admin (User-facing UI uses plain agricultural language)     │
└───────────────────────────────────┬──────────────────────────────────────────┘
                                    │ HTTPS / REST / OpenAPI + JWT + Idempotency
┌───────────────────────────────────▼──────────────────────────────────────────┐
│ Security & API Boundary (app/main.py, app/security.py)                       │
│ PBKDF2-SHA256 + HS256 JWT (JTI Revocation) · RBAC · Tenant Isolation · CORS  │
│ OWASP Security Headers · Sliding-Window Rate Limiter · Idempotency-Key       │
└───────────────────────────────────┬──────────────────────────────────────────┘
                                    │
┌───────────────────────────────────▼──────────────────────────────────────────┐
│ Modular Business Domains (app/domains/)                                      │
│ identity · reference · evidence · loss_diagnosis · interventions · projects  │
│ traceability (GS1 EPCIS 2.0) · observations (OGC SensorThings 2.0)           │
│ evaluation (DiD/ROI/Sensitivity) · verification (Independence/Disputes)      │
│ finance (Double-Entry/Escrow/RBF/Pools/Reversals) · offline_sync · ai · kpis │
└───────────────────┬───────────────────────────────┬──────────────────────────┘
                    │                               │
┌───────────────────▼────────────────┐   ┌──────────▼──────────────────────────┐
│ Relational Operational DB (28 tbl) │   │ Stellar / Soroban Integration Domain│
│ SQLite (WAL, FK=ON) / PG-ready DDL │   │ app/integrations/stellar.py         │
│ Transactional Outbox + Audit Log   │   │ Wallets · Assets · SEP Anchors      │
│ Off-chain Checksummed Uploads      │   │ RPC/Horizon Verifier · Event Indexer│
└────────────────────────────────────┘   └──────────┬──────────────────────────┘
                                                    │ Soroban RPC / Horizon
                                         ┌──────────▼──────────────────────────┐
                                         │ Stellar Testnet Soroban Contracts   │
                                         │ 1. ProjectRegistry                  │
                                         │ 2. EvidenceVerificationRegistry     │
                                         │ 3. FundingEscrow (SAC + RBF + Pool) │
                                         └─────────────────────────────────────┘
```

## 2. Core Trust Boundaries (On-Chain vs Off-Chain)

- **Authoritative operational store (Off-Chain):** Farmer/organisation profiles, personal data, raw research files, checksummed attachments, sensor telemetry, detailed budgets, lot timelines, and case dossiers stay off-chain in the relational database and protected file storage.
- **Shared trust & settlement layer (On-Chain — Stellar/Soroban):** Project identifiers and policy hashes, SHA-256 evidence manifest commitments, accredited independent verifier attestations & dispute flags, multi-party milestone approvals, SAC escrow custody, graduated RBF disbursements, cooperative pool contribution shares, and atomic batch payouts.
- **Physical truth invariant:** Blockchain proves cryptographic integrity and enforces financial rules; it NEVER proves physical harvest or storage reality on its own. Independent accredited verification precedes any verified or results-based release.

## 3. Architecture Decision Records (ADRs)

| ADR | Choice | Rationale |
|---|---|---|
| ADR-01 | Modular domain monolith | Enforces clean module boundaries without premature distributed-systems overhead. |
| ADR-02 | FastAPI + Pydantic v2 | Strong typing, strict validation, automatic OpenAPI contract generation, rich scientific Python ecosystem. |
| ADR-03 | Normalized 28-table relational schema | Replaces flat JSON buckets with proper FKs, check constraints, double-entry ledger, and outbox reliability. |
| ADR-04 | Vanilla PWA + Service Worker | Zero frontend build failures for judges/field deployments; genuine offline queuing and installability. |
| ADR-05 | Three modular Soroban contracts | Separates ProjectRegistry, EvidenceVerificationRegistry, and FundingEscrow to reduce attack surface while enabling cross-contract RBF verification. |
| ADR-06 | Stellar Asset Contracts (SACs) | Uses native XLM/USDC SACs per official Stellar guidance rather than issuing an unnecessary custom token. |
| ADR-07 | Zero-hallucination grounded AI | Deterministic TF-IDF citation retrieval over stored evidence sources ensures every claim is traceable and works offline without API keys. |

## 4. Failure-Mode & Effects Analysis (FMEA)

| Failure Mode | System Behaviour |
|---|---|
| Stellar RPC / internet unreachable | Agricultural workflows continue uninterrupted; commitments queue safely in `chain_commitments` (`queued`) and `domain_events_outbox`. |
| Duplicate HTTP / offline submission | `Idempotency-Key` header and `client_uuid` recognize duplicates safely without creating double records or double payouts. |
| Conflicting offline measurements | Never uses blind last-write-wins; preserves both readings in `sync_conflicts` for explicit operator resolution (`kept_existing`, `accepted_incoming`, `merged_both`). |
| Out-of-range / uncalibrated sensor reading | Automatically marked `flagged_anomaly` with explicit reason and surfaced in the Integrity Scanner. |
| Verification dispute opened | Immediately marks case `disputed` and freezes all linked un-released milestones both off-chain and on-chain. |
| Self-verification attempt | Blocked at both application (`403`) and Soroban contract (`SelfVerificationForbidden`) levels. |
| Accounting mistake | Historical journals are never mutated; explicit reversing double-entry journals preserve full audit lineage. |
| Corrupted attachment file | `GET /api/attachments/{id}/verify` recomputes SHA-256 and flags `corrupted_checksum_mismatch`. |
