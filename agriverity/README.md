![AgriVerity — Stop Losing 14%–30% of Every Harvest. Fund Verified Outcomes.](app/static/media/agriverity-advert-banner.jpg)

# AgriVerity

**Stop Losing 14%–30% of Every Harvest. Fund Only Verified Outcomes.**

*An end-to-end agricultural post-harvest loss intelligence, harvest-to-market traceability, independent field verification, and conditional outcomes-financing platform — built for cooperatives, agribusinesses, impact investors, donors, researchers, and auditors.*

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-146c43.svg)](LICENSE)
[![Python Tests](https://img.shields.io/badge/Python%20Tests-30%20Passing-146c43.svg)](#automated-verification--testing)
[![Smart Contract Tests](https://img.shields.io/badge/Soroban%20Contract%20Tests-9%20Passing-1a56a8.svg)](#automated-verification--testing)
[![Live Testnet Proof](https://img.shields.io/badge/Settlement%20Proof-18%20Confirmed%20TXs-146c43.svg)](#live-settlement--verification-proof)

> **Launch & Commercial Kit:** See [`docs/ADVERT_AND_LAUNCH_KIT.md`](docs/ADVERT_AND_LAUNCH_KIT.md) for campaign banners, elevator pitches, institutional launch posts, and a 60-second demo storyboard.

---

## Table of Contents

- [Part I — Executive & Product Overview (Non-Technical & Investor Guide)](#part-i--executive--product-overview)
  - [The Problem We Solve](#the-problem-we-solve)
  - [How AgriVerity Works (4 Simple Steps)](#how-agriverity-works)
  - [Who Uses AgriVerity](#who-uses-agriverity)
  - [Complete Product Walkthrough (Public Portal + 15 Workspace Modules)](#complete-product-walkthrough)
  - [Instant Demo Access (6 Ready-to-Use Role Workspaces)](#instant-demo-access-6-role-workspaces)
  - [Market Readiness & Honest Governance](#market-readiness--honest-governance)
- [Part II — Technical Architecture, Setup & Verification Guide](#part-ii--technical-architecture-setup--verification-guide)
  - [Quick Start (One-Command Demo Launch)](#quick-start-one-command-demo-launch)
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

![AgriVerity Farm-to-Escrow Solution Flow](app/static/media/agriverity-solution-flow.jpg)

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

