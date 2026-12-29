# API Contracts & Open Standards Interoperability

Interactive OpenAPI documentation is served live at `/docs` and `/openapi.json`.

## 1. GS1 EPCIS 2.0 (Supply-Chain Traceability)

- **Export:** `GET /api/lots/{lot_id}/epcis` emits a standards-compliant GS1 EPCIS 2.0 JSON-LD `EPCISDocument` (`https://ref.gs1.org/standards/epcis/2.0.0/epcis-context.jsonld`) mapping AgriVerity events to CBV `bizStep`, `disposition`, `quantityList`, `readPoint`, and `sensorElementList`.
- **Import:** `POST /api/lots/{lot_id}/epcis` ingests external EPCIS 2.0 event lists directly into an agricultural lot timeline.

## 2. OGC SensorThings API 2.0 (IoT, Laboratory & Human Observations)

- **Feed:** `GET /api/sensorthings/v2.0` exposes registered `Things`, `Datastreams`, and `Observations` with calibration references, SI-normalised readings, and quality status flags.
- **Ingestion:** `POST /api/sensorthings/v2.0/Observations` accepts SensorThings observation payloads keyed by `device_uid`, automatically applying unit normalisation and calibrated range anomaly checks.

## 3. Offline-First PWA Synchronisation Protocol

- **Service Worker (`/sw.js`) & Manifest (`/manifest.json`)**: Caches the web application shell for intermittent rural connectivity.
- **Durable Client Queue**: Stores field `loss_assessment`, `observation`, and `lot_event` operations locally with client-generated UUIDs (`client_uuid`).
- **Batch Sync (`POST /api/sync/batch`)**:
  - New `client_uuid` → applied and persisted.
  - Identical `client_uuid` + identical values → recognised idempotently (`duplicate_count`).
  - Identical `client_uuid` + conflicting measurement values → preserved in `sync_conflicts` without overwriting data.
- **Conflict Resolution (`POST /api/sync/conflicts/{id}/resolve`)**: Supports `kept_existing`, `accepted_incoming`, or `merged_both` with full audit trail.

## 4. CSV Bulk Interoperability & Accounting Exports

- `GET /api/exports/loss-assessments.csv` — downloads structured multi-dimensional loss records.
- `POST /api/imports/loss-assessments.csv` — validates and imports bulk survey/field loss spreadsheets with row-level error reporting.
- `GET /api/exports/ledger.csv` — exports balanced double-entry accounting journals (`project_id` filter supported) for external ERP and institutional audits.

## 5. Governance, Exception & Verification Endpoints

- `PATCH /api/users/{user_id}` — admin-only team role, organisation, and active-status management.
- `PATCH /api/observations/{observation_id}/review` — resolve or confirm flagged sensor anomalies (`valid`, `flagged_anomaly`, `rejected`) with review notes and audit log entry.
- `POST /api/milestones/{milestone_id}/resolve-dispute` — admin-only dispute resolution (`clear_dispute=true` unfreezes milestone; `false` records final hold rationale).
- `GET /api/stellar/accounts/{public_key}/balance` — server-side payout account balance check (avoids client-side third-party Horizon calls).
- `GET /api/public/overview` & `GET /api/public/verify/{digest}` — zero-PII public transparency summary and instant audit seal verification.
