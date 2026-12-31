![AgriVerity — Stop Losing 14%–30% of Every Harvest. Fund Verified Outcomes.](agriverity/app/static/media/agriverity-advert-banner.jpg)

# AgriVerity

**Stop Losing 14%–30% of Every Harvest. Fund Only Verified Outcomes.**

*An end-to-end agricultural post-harvest loss intelligence, harvest-to-market traceability, independent field verification, and conditional outcomes-financing platform — built for cooperatives, agribusinesses, impact investors, donors, researchers, and auditors.*

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-146c43.svg)](LICENSE)
[![Python Tests](https://img.shields.io/badge/Python%20Tests-31%20Passing-146c43.svg)](#automated-verification--testing)
[![Smart Contract Tests](https://img.shields.io/badge/Soroban%20Contract%20Tests-9%20Passing-1a56a8.svg)](#automated-verification--testing)
[![Live Testnet Proof](https://img.shields.io/badge/Settlement%20Proof-18%20Confirmed%20TXs-146c43.svg)](#live-settlement--verification-proof)

> **Launch & Commercial Kit:** See [`agriverity/docs/ADVERT_AND_LAUNCH_KIT.md`](agriverity/docs/ADVERT_AND_LAUNCH_KIT.md) for campaign banners, elevator pitches, institutional launch posts, and a 60-second demo storyboard.

---

## Table of Contents

- [Part I — Executive & Product Overview (Non-Technical & Investor Guide)](#part-i--executive--product-overview)
  - [The Problem We Solve](#the-problem-we-solve)
  - [How AgriVerity Works (4 Simple Steps)](#how-agriverity-works)
  - [Who Uses AgriVerity](#who-uses-agriverity)
  - [Complete Product Walkthrough (Public Portal + 15 Workspace Modules)](#complete-product-walkthrough)
  - [Instant Demo Access (6 Ready-to-Use Role Workspaces)](#instant-demo-access-6-role-workspaces)
  - [Market Readiness & Honest Governance](#market-readiness--honest-governance)
- [Part II — Technical Architecture, How to Run & Verification Guide](#part-ii--technical-architecture-how-to-run--verification-guide)
  - [How to Run](#how-to-run)
  - [Docker Compose Deployment](#docker-compose-deployment)
  - [Environment Variables (No Secrets Included)](#environment-variables-no-secrets-included)
  - [System Architecture & Trust Boundaries](#system-architecture--trust-boundaries)
  - [Live Settlement & Verification Proof](#live-settlement--verification-proof)
  - [Open Standards & Interoperability](#open-standards--interoperability)
  - [Security, Financial Invariants & Data Governance](#security-financial-invariants--data-governance)
  - [Automated Verification & Testing](#automated-verification--testing)
  - [Repository Structure & Documentation Index](#repository-structure--documentation-index)
  - [Honest Scope, Disclosures & Roadmap](#honest-scope-disclosures--roadmap)
  - [License](#license)

---

# Part I — Executive & Product Overview

## The Problem We Solve

Across emerging agricultural value chains, **14% to 30% of harvested food is lost or downgraded** between farm, storage, transport, and wholesale market. The tragedy is not a lack of proven solutions — hermetic grain storage, ventilated produce crates, solar dryers, and evaporative cool chambers are well proven. The real bottleneck is **accountability**:

1. **Fragmented Knowledge**: Agricultural studies, field measurements, sensor readings, and project reports sit in disconnected spreadsheets and PDFs, making it impossible to separate real farm measurements from rough estimates.
2. **Hidden Loss Dimensions**: Weight lost, quality grade drops, and financial value lost are blurred into single misleading averages, hiding where value actually leaks.
3. **Upfront Grants Without Proof**: Agricultural funding is typically disbursed upfront against paper receipts rather than verified loss reductions — weakening investor confidence and leaving high-performing cooperatives underfunded.
4. **Rural Connectivity Reality**: Field officers and warehouse clerks work in areas with intermittent mobile signal, where standard cloud dashboards fail or overwrite conflicting field measurements.

---

## How AgriVerity Works

![AgriVerity Farm-to-Escrow Solution Flow](agriverity/app/static/media/agriverity-solution-flow.jpg)

AgriVerity connects the entire post-harvest journey into **one transparent, human-friendly operating loop** — keeping underlying cryptographic and settlement infrastructure completely invisible to everyday agricultural users:

1. **Diagnose & Choose Proven Solutions**: Pinpoint crop losses across 13 farm-to-market stages, keep weight, grade, and financial impact distinct, and compare solutions backed by cited FAO, Ceres2030, IFPRI, APHLIS, and WRI research — complete with risks, prerequisites, and counter-evidence.
2. **Track Every Harvest Batch & Storage Check**: Register harvest batches with printable QR bag/crate passports, monitor calibrated moisture and temperature sensors with automatic alerts, and keep capturing data offline when rural signal drops.
3. **Verify Outcomes Independently**: Independent auditors inspect uploaded weighing logs and lab files, tick through structured quality checklists, and sign tamper-evident review records. Self-verification and same-organisation approval are blocked automatically, and flagging a dispute immediately pauses payouts.
4. **Release Funding on Proven Results**: Donors and cooperatives lock capital in conditional escrow or co-funding pools. Funds unlock automatically in graduated tiers only when independent verification confirms real crop-loss reduction — with balanced double-entry books and one-click batch payouts to farmers and suppliers.

---

## Who Uses AgriVerity

| Stakeholder | Core Pain Solved | What AgriVerity Delivers |
|---|---|---|
| **Agricultural Cooperatives & Storage Operators** | Unmeasured spoilage, buyer quality disputes, lack of working capital | Offline field loss tracking, printable harvest batch QR tags, silo moisture alerts, site issue logs, and verified quality proof for buyers and lenders |
| **Impact Investors, Donors & Development Programmes** | Capital disbursed without verified field impact or audit visibility | Conditional escrow, cooperative co-funding pools with proportional refunds, graduated outcome-based payouts, and balanced double-entry accounting books |
| **Independent Auditors & Assurance Bodies** | Fragmented paper files, unverifiable spreadsheets, conflict-of-interest risks | Structured quality checklists, checksummed document downloads, enforced reviewer independence, tamper-evident audit seals, and instant dispute freezes |
| **Agricultural Researchers & Policy Analysts** | Conflicting data quality, unattributed estimates, missing counter-evidence | Cited research repository preserving original licences, treated-vs-comparison farm impact models, sensitivity analysis, and a zero-hallucination research assistant |
| **Field Officers & Warehouse Clerks** | Poor rural connectivity and complex technical software | Clean offline-first web app usable on any phone or laptop with durable local queuing and safe conflict review when signal returns |

---

## Complete Product Walkthrough

### A. Public Transparency & Verification Portal (No Account Required)
Opening `http://127.0.0.1:8000` immediately presents a privacy-safe, investor-ready public portal:
- **Live Programme Snapshot**: Real-time summary of cited studies, active multi-country pilots, capital held in escrow, verified payouts, and balanced accounting status.
- **Interactive Post-Harvest Savings Estimator**: Model harvest volume (10–250 tonnes) across **Maize**, **Irish Potatoes**, **Tomatoes**, and **Dry Beans** to preview food saved, farmer income recovered, outcome-payout unlock tiers, and avoided CO₂e emissions.
- **Active Multi-Country Pilot Showcase**: Zero-PII overview of active demonstration programmes in Kenya (Nakuru Maize, Nyandarua Irish Potatoes) and Ghana (Kumasi Tomatoes).
- **Public Research Library**: Search cited global literature with preserved licences, limitations, and counter-evidence.
- **How Trust Works & Instant Record Verifier**: Anyone can paste a report verification code or official payout receipt reference to confirm record integrity and settlement finality without logging in or viewing personal farmer data.

### B. Authenticated Role-Based Workspace (15 Complete Modules)
Signing in opens a tailored workspace showing only the modules and actions permitted for each user's role:

1. **Executive Dashboard**: Live KPIs, interactive Harvest-to-Market Loss Hotspot chart, Escrow Capital Allocation donut chart, 13-Stage Research Coverage Map, Cross-Programme Impact Outcomes, recent activity log, and printable Executive Brief.
2. **Research Library**: Full provenance tracking across 7 source types, bulk structured dataset import (enforcing original licences and skipping duplicates), atomic extracted claims, file uploads with integrity verification & download, and tamper-evident record sealing.
3. **Crop Loss Tracker**: 13 value-chain stages keeping weight loss, quality grade drops, financial value loss, food safety flags, and loss destination strictly separate — with hotspot charts, top causes, CSV spreadsheet import/export, and project/batch linking.
4. **Solution Finder & ROI Comparison**: Context-aware comparison across crop, stage, climate, and budget with 3-scenario (Conservative / Expected / Best Case) financial projections, prerequisites, counter-evidence warnings, and an honest *Insufficient Evidence* guard whenever data is absent.
5. **Field Research Assistant & Data Quality Alerts**: Ask practical storage and handling questions and receive answers strictly grounded in cited library studies (never fabricating claims), paired with an automated data-quality alert scanner with direct click-through inspection.
6. **Projects & Milestones**: Version-locked project targets & policy seals, status lifecycle governance, field issue logging & resolution, multi-party milestone sign-offs, outcome-based payout linking, dispute freezes & admin dispute resolution, and printable/downloadable Executive Impact Reports.
7. **Harvest Batch Tracking**: Farm-to-buyer handover timelines, printable **Harvest Batch QR Passports** for bags and crates, and industry-standard supply-chain data exchange (GS1 EPCIS 2.0 compatible export/import).
8. **Storage Sensors & Lab Checks**: Calibrated sensor & laboratory instrument registry, automatic unit conversion (`°F → °C`, `tonnes/bags → kg`, `mL → L`), automatic out-of-range anomaly flagging, alert review/clearance workflow, and live telemetry feed export (OGC SensorThings 2.0 compatible).
9. **Crops & Collection Sites**: Manage tracked commodities, varieties, market reference prices ($/kg), perishability profiles, quality attributes, and geographic collection hubs with climate zones and GPS coordinates.
10. **Offline Field Sync**: Installable offline web app with local queue persistence, offline mode simulator, duplicate-safe batch upload, and side-by-side human conflict resolution (*Keep Existing*, *Use Incoming*, or *Keep Both* — never blind last-write-wins).
11. **Impact & Savings**: Rigorous evaluation models supporting *Before & After* (explicitly labelled descriptive/non-causal), *Matched Farms*, *Treated vs. Comparison Farms* (Difference-in-Differences with trend charts), and *Randomised Trials* — calculating ROI, payback months, price/cost sensitivity, CO₂e avoided, and water saved.
12. **Independent Review**: Interactive quality assurance checklists, clickable evidence file inspection, enforced reviewer independence (blocking self-verification and same-organisation approval), instant escrow payout freezes on dispute, and admin dispute resolution.
13. **Funding, Escrow & Payouts**: Conditional escrow agreements, multi-funder cooperative co-funding pools with share tracking and proportional refunds on cancellation, graduated outcome-based payouts, atomic multi-farmer/supplier batch payouts, balanced double-entry accounting books (`Debits == Credits`) with immutable reversing entries and **CSV ledger export**, custody-gated Warehouse Storage Receipts, and insurer-governed Crop Insurance Claims.
14. **Audit & Receipts**: Privacy-safe report seal verification, official payout receipt verification, live treasury balance inspection, supported settlement currencies, local mobile-money/bank payout corridor capability matrix with indicative FX preview, and reconciled official event logs.
15. **Organisation & Admin**: Partner organisation directory (cooperatives, funders, auditors, insurers, storage operators, logistics, research institutes), **Team Directory & Role/Status Management**, external partner notification webhooks & delivery queue, one-click integrity-verified live database backups, and append-only platform activity log.

---

## Instant Demo Access (6 Role Workspaces)

Click **Sign In** (`http://127.0.0.1:8000/#signin`) to create your own account or click any of the **6 pre-configured role cards** to enter immediately:

| Role | Name | Demo Email | Password | Primary Workspace Focus |
|---|---|---|---|---|
| **Platform Admin** | Edwin Mwangi | `admin@agriverity.org` | `AgriVerity2026!` | Full platform governance, team roles, dispute resolution & live backups |
| **Independent Auditor** | Dr. Amina Ochieng | `verifier@assurance-ea.org` | `Verifier2026!` | Quality checklists, independent sign-off, dispute freezes & audit seals |
| **Impact Funder** | Lukas Weber | `funder@impactfund.org` | `Funder2026!` | Escrow pools, outcome payouts, farmer batch payments & balanced books |
| **Cooperative Manager** | Grace Wanjiku | `manager@nakuru-coop.org` | `Manager2026!` | Programmes, milestones, harvest QR passports, crops/sites & site issues |
| **Research Analyst** | Dr. Samuel Mensah | `analyst@agriverity.org` | `Analyst2026!` | Research library, solution ROI comparisons, impact models & research AI |
| **Field Officer** | Peter Kamau | `field@nakuru-coop.org` | `Field2026!` | Offline field mode, rural sync conflicts, crop loss capture & bag tagging |

---

## Market Readiness & Honest Governance

AgriVerity is designed to earn institutional trust from day one:
- **Zero Tech-Stack Jargon on the Product**: Farmers, cooperative managers, food buyers, and donors experience a clean, intuitive agricultural finance and operations platform — never cryptic developer terminology.
- **Radical Data Honesty**: Cited research sources retain original licences and limitations; conflicting findings are preserved as counter-evidence; illustrative pilot programmes are clearly labelled `[Demo Pilot]` and never presented as empirical field outcomes.
- **Strict Regulatory Boundaries**: Warehouse receipt collateralisation remains gated until enforceable custodian licence and legal title are confirmed; licensed insurers retain binding insurance claim authority; local mobile-money/bank fiat rails (M-Pesa, PesaLink) are clearly surfaced as integration-ready partner interfaces requiring licensed provider agreements.

---

# Part II — Technical Architecture, How to Run & Verification Guide

## How to Run

### Prerequisites
- **Python 3.11+** (verified on Python 3.12 and 3.15)
- **Optional (smart contract compilation/testing)**: Rust toolchain (`cargo`, `wasm32v1-none` target) & Stellar CLI (`stellar`)

### Clone, Setup & One-Command Demo Start

```bash
git clone https://github.com/Edwin420s/AgriVerity.git && cd AgriVerity/agriverity && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && cp -n .env.example .env && .venv/bin/python scripts/seed_demo.py && .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Or if you already cloned the repository:

```bash
cd agriverity && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && cp -n .env.example .env && .venv/bin/python scripts/seed_demo.py && .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Once running, open:
- **Web Application (Public Portal & Workspaces)**: http://127.0.0.1:8000
- **Interactive OpenAPI / Swagger Docs**: http://127.0.0.1:8000/docs
- **Health Check Endpoint**: http://127.0.0.1:8000/health

> To reset the local demo database cleanly at any time, run: `cd agriverity && .venv/bin/python scripts/seed_demo.py --force`

---

## Docker Compose Deployment

```bash
cd agriverity
cp -n .env.example .env
docker compose up --build
```

The container automatically runs the idempotent seed script on startup, persists data in a named Docker volume (`agriverity_data`), and exposes a built-in `/health` container healthcheck on port `8000`.

---

## Environment Variables (No Secrets Included)

Copy `agriverity/.env.example` to `agriverity/.env`. All pre-populated contract IDs are public Stellar Testnet addresses; **no private keys or secrets are committed anywhere in this repository**.

| Variable | Default (`.env.example`) | Purpose |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./data/agriverity.db` | Relational operational database path (PostgreSQL-compatible DDL) |
| `UPLOADS_DIR` | `./data/uploads` | Off-chain storage for SHA-256 checksummed evidence files & backups |
| `AUTH_ENABLED` | `true` | Enforces signed Bearer JWT on protected workspace APIs (public portal remains open) |
| `JWT_SECRET` | `change-this-to-a-long-random-secret-in-production` | HS256 JWT signing secret (replace with 32+ byte random value in production) |
| `JWT_EXP_MINUTES` | `720` | Access token lifetime in minutes |
| `ALLOWED_ORIGINS` | `http://127.0.0.1:8000,http://localhost:8000` | Explicit CORS origin whitelist |
| `RATE_LIMIT_PER_MINUTE` | `600` | Sliding-window per-client request rate limit |
| `STELLAR_ENABLED` | `true` | Enables Stellar/Soroban settlement verification & audit seal integration |
| `STELLAR_NETWORK` | `testnet` | Target settlement network (`testnet` or `mainnet`) |
| `STELLAR_RPC_URL` | `https://soroban-testnet.stellar.org` | Soroban JSON-RPC endpoint |
| `STELLAR_HORIZON_URL` | `https://horizon-testnet.stellar.org` | Stellar Horizon REST endpoint |
| `STELLAR_PROJECT_REGISTRY_ID` | `CCAFVUFIBP3J2FBSXLLABCSZDQOLN2CKYQLD4UBUYIACIUSQMPB25VRI` | Deployed `ProjectRegistry` contract ID |
| `STELLAR_EVIDENCE_VERIFICATION_ID` | `CCBMITRWFER6CIRXRCKP3RYIMCVHS5N77JVVVHAXLM5EIYCLT4EVKAXU` | Deployed `EvidenceVerificationRegistry` contract ID |
| `STELLAR_FUNDING_ESCROW_ID` | `CDCVWID4FFPJYI5YW32JUDQ7WRVSHKBSYPG5Y7L2PSKRTFWQXHYXMDTN` | Deployed `FundingEscrow` contract ID |
| `STELLAR_NATIVE_SAC_ID` | `CDLZFC3SYJYDZT7K67VZ75HPJVIEUVNIXF47ZG2FB2RMQQVU2HHGCYSC` | Native XLM Stellar Asset Contract (SAC) |
| `STELLAR_SIGNER_MODE` | `external` | Non-custodial external signing mode (`external` or local `cli_testnet`) |

---

## System Architecture & Trust Boundaries

AgriVerity uses a clean **domain-driven modular monolith** paired with a **3-contract Rust Soroban settlement suite** and a zero-build **Offline-First Progressive Web App**:

```text
┌──────────────────────────────────────────────────────────────────────────────┐
│ Experience Layer: Responsive Offline-First Web App (HTML/CSS/SVG/JS + SW)    │
│ Public Transparency Portal · Split-Screen Auth · 15 Role-Scoped Modules      │
└───────────────────────────────────┬──────────────────────────────────────────┘
                                    │ HTTPS / REST / OpenAPI + Bearer JWT + Idempotency
┌───────────────────────────────────▼──────────────────────────────────────────┐
│ Security & API Boundary (app/main.py, app/security.py, app/schemas.py)       │
│ PBKDF2-SHA256 · HS256 JWT (JTI Revocation) · 7-Role RBAC · Tenant Checks     │
│ OWASP Security Headers · Sliding-Window Rate Limiter · Strict Pydantic v2    │
└───────────────────────────────────┬──────────────────────────────────────────┘
                                    │
┌───────────────────────────────────▼──────────────────────────────────────────┐
│ 15 Modular Business Domains (app/domains/)                                   │
│ identity · reference · evidence · loss_diagnosis · interventions · projects  │
│ traceability (GS1 EPCIS 2.0) · observations (OGC SensorThings 2.0)           │
│ evaluation (DiD/ROI/Sensitivity) · verification (Independence/Disputes)      │
│ finance (Double-Entry/Escrow/RBF/Pools/Reversals) · offline_sync · ai · ops  │
└───────────────────┬───────────────────────────────┬──────────────────────────┘
                    │                               │
┌───────────────────▼────────────────┐   ┌──────────▼──────────────────────────┐
│ Normalized Relational DB (28 tbl)  │   │ Settlement & Audit Integration      │
│ SQLite (WAL, FK=ON) / PG-ready DDL │   │ app/integrations/stellar.py         │
│ Transactional Outbox + Audit Log   │   │ Wallets · Assets · SEP Anchors      │
│ Checksummed Off-Chain File Vault   │   │ Live RPC/Horizon Verifier · Indexer │
└────────────────────────────────────┘   └──────────┬──────────────────────────┘
                                                    │ Soroban RPC / Horizon
                                         ┌──────────▼──────────────────────────┐
                                         │ Modular Soroban Smart Contracts     │
                                         │ 1. ProjectRegistry                  │
                                         │ 2. EvidenceVerificationRegistry     │
                                         │ 3. FundingEscrow (SAC + RBF + Pool) │
                                         └─────────────────────────────────────┘
```

### Core On-Chain vs. Off-Chain Principle
- **Off-Chain (Private & Operational)**: Farmer details, organisation records, raw uploaded PDFs/CSVs, sensor streams, budgets, and detailed case dossiers remain strictly off-chain in the relational database and protected file storage.
- **On-Chain (Shared Accountability & Settlement)**: Versioned project policy hashes, tamper-evident SHA-256 evidence manifests, accredited independent verifier attestations, dispute flags, multi-party milestone approvals, SAC escrow custody, graduated RBF calculations, proportional pool refunds, and atomic batch payouts.
- **Physical Truth Rule**: Cryptographic seals prove record integrity and enforce escrow rules — they never substitute for independent human field verification.

---

## Live Settlement & Verification Proof

All three modular Rust Soroban contracts (`soroban-sdk = "23.5.3"`, target `wasm32v1-none`) are compiled, tested, and verified end-to-end on **Stellar Testnet** (complete log of all 18 confirmed transaction hashes in [`agriverity/testnet_deployment.json`](agriverity/testnet_deployment.json) and [`agriverity/docs/STELLAR_INTEGRATION.md`](agriverity/docs/STELLAR_INTEGRATION.md)):

| Contract | Stellar Testnet Contract ID | Public Explorer |
|---|---|---|
| **`ProjectRegistry`** | `CCAFVUFIBP3J2FBSXLLABCSZDQOLN2CKYQLD4UBUYIACIUSQMPB25VRI` | [Inspect Contract ↗](https://stellar.expert/explorer/testnet/contract/CCAFVUFIBP3J2FBSXLLABCSZDQOLN2CKYQLD4UBUYIACIUSQMPB25VRI) |
| **`EvidenceVerificationRegistry`** | `CCBMITRWFER6CIRXRCKP3RYIMCVHS5N77JVVVHAXLM5EIYCLT4EVKAXU` | [Inspect Contract ↗](https://stellar.expert/explorer/testnet/contract/CCBMITRWFER6CIRXRCKP3RYIMCVHS5N77JVVVHAXLM5EIYCLT4EVKAXU) |
| **`FundingEscrow`** *(Escrow + Graduated RBF + Coop Pool + Batch Payout)* | `CDCVWID4FFPJYI5YW32JUDQ7WRVSHKBSYPG5Y7L2PSKRTFWQXHYXMDTN` | [Inspect Contract ↗](https://stellar.expert/explorer/testnet/contract/CDCVWID4FFPJYI5YW32JUDQ7WRVSHKBSYPG5Y7L2PSKRTFWQXHYXMDTN) |
| **Native XLM SAC** *(Testnet Settlement Asset)* | `CDLZFC3SYJYDZT7K67VZ75HPJVIEUVNIXF47ZG2FB2RMQQVU2HHGCYSC` | [Inspect Asset Contract ↗](https://stellar.expert/explorer/testnet/contract/CDLZFC3SYJYDZT7K67VZ75HPJVIEUVNIXF47ZG2FB2RMQQVU2HHGCYSC) |

### Highlighted End-to-End Confirmed Testnet Transactions (18 Total)
- **Register Project #1 (Nakuru Maize)**: [`9bcc5d4a5219b1cf84cb76499cb12c18f2a31ac679622d14eddf9459318dc01f`](https://stellar.expert/explorer/testnet/tx/9bcc5d4a5219b1cf84cb76499cb12c18f2a31ac679622d14eddf9459318dc01f)
- **SHA-256 Evidence Commitment #1**: [`be50f6f478cc2180c8822016a0a53f71c7dca7f00488d404f2b2861663db820c`](https://stellar.expert/explorer/testnet/tx/be50f6f478cc2180c8822016a0a53f71c7dca7f00488d404f2b2861663db820c)
- **Independent Verifier Attestation (Approved: 18.5% → 7.2% loss)**: [`4e8cf2686da2e9ea9accd3cfc021b3c3ba8a87d94618e85339f227ebe2d350ca`](https://stellar.expert/explorer/testnet/tx/4e8cf2686da2e9ea9accd3cfc021b3c3ba8a87d94618e85339f227ebe2d350ca)
- **Cooperative Co-Funding Pool Deposits (7 XLM Funder + 3 XLM Coop Match)**: [`54ffbf0dce37949ebe66f9d264ae5b4544eeb02f204dca804e6aea71e9aebdb9`](https://stellar.expert/explorer/testnet/tx/54ffbf0dce37949ebe66f9d264ae5b4544eeb02f204dca804e6aea71e9aebdb9) & [`65c9f368fd63b78b8c3c85cd3614540b6f41653e119d13b59d2cf95fb4130084`](https://stellar.expert/explorer/testnet/tx/65c9f368fd63b78b8c3c85cd3614540b6f41653e119d13b59d2cf95fb4130084)
- **Cross-Contract Verified RBF Payout (5 XLM transferred from Escrow SAC to Cooperative)**: [`620dc45f12b1e3bf8fafef89647a875152af46654aff07ab627d67f892659f1a`](https://stellar.expert/explorer/testnet/tx/620dc45f12b1e3bf8fafef89647a875152af46654aff07ab627d67f892659f1a)

---

## Open Standards & Interoperability

- **GS1 EPCIS 2.0 JSON-LD**: `GET /api/lots/{id}/epcis` and `POST /api/lots/{id}/epcis` for standards-compliant supply-chain event exchange.
- **OGC SensorThings API 2.0**: `GET /api/sensorthings/v2.0` and `POST /api/sensorthings/v2.0/Observations` for calibrated IoT and laboratory telemetry.
- **FAO FLW & WRI FLW Protocol Alignment**: 13 value-chain stages keeping physical quantity, quality grade, economic value, and material destinations explicitly distinct.
- **Accounting & Spreadsheet Exports**: `GET /api/exports/loss-assessments.csv`, `POST /api/imports/loss-assessments.csv`, `GET /api/exports/ledger.csv`, and `GET /api/projects/{id}/impact-report?format=markdown`.
- **HMAC-SHA256 Webhooks & Transactional Outbox**: Reliable event notification delivery for cooperative ERPs and donor portals.

---

## Security, Financial Invariants & Data Governance

- **Authentication & Access Control**: Salted PBKDF2-HMAC-SHA256 password hashing (200,000 iterations), HS256 JWT tokens with JTI revocation on logout, 7-role RBAC matrix, and organisation tenant isolation.
- **HTTP & API Hardening**: OWASP headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, strict `Content-Security-Policy`), sliding-window rate limiting, and HTTP `Idempotency-Key` deduplication.
- **Non-Custodial Key Hygiene**: Public addresses (`G...` / `C...`) only; secret keys (`S...`) are rejected at validation (`422`) and never stored anywhere.
- **Financial & Assurance Invariants**: Strict double-entry trial balance (`Debits == Credits`), immutable reversing entries, checks-effects-interactions anti-double-release guards, verifier independence enforcement (both backend and contract levels), automatic dispute freezes, and overflow-checked Soroban arithmetic.

---

## Automated Verification & Testing

```bash
# 1. Run all 31 automated Python backend, security, escrow, RBF, offline-sync & interop tests
cd agriverity && .venv/bin/pytest -v tests

# 2. Run all 9 Rust Soroban smart-contract unit, adversarial & cross-contract RBF tests
cargo test --manifest-path agriverity/contracts/Cargo.toml

# 3. Compile optimized Soroban WASM release binaries
cargo build --manifest-path agriverity/contracts/Cargo.toml --target wasm32v1-none --release

# 4. Verify a live Stellar Testnet payout transaction via API (with server running on :8000)
curl -s http://127.0.0.1:8000/api/stellar/tx/620dc45f12b1e3bf8fafef89647a875152af46654aff07ab627d67f892659f1a/verify
```

---

## Repository Structure & Documentation Index

```text
AgriVerity/
├── README.md                    # Executive & technical overview
├── LICENSE                      # Apache-2.0
└── agriverity/
    ├── app/
    │   ├── main.py              # FastAPI application & OpenAPI routes (50+ endpoints)
    │   ├── config.py            # Environment configuration & boundaries
    │   ├── db.py                # 28-table normalized relational schema (WAL + FK)
    │   ├── schemas.py           # Strict Pydantic v2 validation models
    │   ├── security.py          # PBKDF2-SHA256, HS256 JWT + JTI revocation, RBAC, OWASP headers
    │   ├── domains/             # 15 modular business domains (evidence, losses, finance, etc.)
    │   ├── integrations/stellar.py  # Settlement verification, asset/anchor registries, event indexer
    │   └── static/              # Zero-build Offline-First PWA (HTML, CSS, SVG charts, JS, SW)
    ├── contracts/               # 3-crate Rust Soroban workspace (wasm32v1-none)
    │   ├── project-registry/
    │   ├── evidence-verification/
    │   └── funding-escrow/
    ├── scripts/
    │   ├── seed_demo.py         # Idempotent seed loader (--force to cleanly rebuild)
    │   └── deploy_testnet.sh    # Reproducible Testnet deployment & invocation script
    ├── tests/                   # 31 automated Python tests across 7 test modules
    ├── docs/                    # Complete product, architecture, security & launch documentation
    ├── testnet_deployment.json  # Public Testnet contract IDs & 18 confirmed tx hashes
    ├── Dockerfile & docker-compose.yml
    └── README.md                # Application-scoped documentation
```

### Detailed Documentation
- [`agriverity/docs/PRODUCT_SCOPE.md`](agriverity/docs/PRODUCT_SCOPE.md) — Scientific rigor, 7 evidence classes & 13 value-chain stages
- [`agriverity/docs/ARCHITECTURE.md`](agriverity/docs/ARCHITECTURE.md) — System design, Architecture Decision Records (ADRs) & FMEA
- [`agriverity/docs/API_AND_INTEROPERABILITY.md`](agriverity/docs/API_AND_INTEROPERABILITY.md) — GS1 EPCIS 2.0, OGC SensorThings 2.0, Offline Sync & CSV specs
- [`agriverity/docs/SECURITY_AND_THREAT_MODEL.md`](agriverity/docs/SECURITY_AND_THREAT_MODEL.md) — OWASP ASVS controls & smart-contract threat model
- [`agriverity/docs/STELLAR_INTEGRATION.md`](agriverity/docs/STELLAR_INTEGRATION.md) — Full 18-step live Testnet verification proof & deployment guide
- [`agriverity/docs/DATA_GOVERNANCE.md`](agriverity/docs/DATA_GOVERNANCE.md) — Privacy boundaries, licensing & integrity policies
- [`agriverity/docs/IMPLEMENTATION_STATUS.md`](agriverity/docs/IMPLEMENTATION_STATUS.md) — Complete capability verification matrix & honest boundaries
- [`agriverity/docs/ADVERT_AND_LAUNCH_KIT.md`](agriverity/docs/ADVERT_AND_LAUNCH_KIT.md) — Commercial positioning, visuals & demo storyboard
- [`agriverity/contracts/README.md`](agriverity/contracts/README.md) — Smart contract workspace reference

---

## Honest Scope, Disclosures & Roadmap

- **Cited Public Research vs. Illustrative Pilots**: Global research entries accurately cite real public FAO, Ceres2030, IFPRI, APHLIS, and WRI literature with original licences. Demo pilot projects, lots, evaluations, warehouse receipts, insurance claims, and escrow pools are clearly labelled **`[Demo Pilot]` / `Illustrative Demo`** and must never be misrepresented as empirical field impact.
- **Regulated Local Fiat Off-Ramps**: The payment corridor capability registry and FX/fee accounting are implemented end-to-end; live conversion into local fiat rails (M-Pesa B2C, bank EFT) requires commercial agreements and KYC/AML onboarding with licensed local payment anchors/PSPs.
- **Mainnet Institutional Custody**: Smart contracts are compiled, adversarially tested (9/9 Rust tests), and verified live on Stellar Testnet; obtain an independent external smart-contract security audit and institutional multi-signature signers before routing real mainnet funds.

---

## License

Apache License 2.0 — see [`LICENSE`](LICENSE).
