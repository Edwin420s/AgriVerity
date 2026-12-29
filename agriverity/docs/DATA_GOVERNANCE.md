# Data Governance & Privacy Policy

1. **Source Licensing & Attribution**: Every imported study or dataset retains its original licence (e.g., CC BY 4.0, CC BY-NC-SA 3.0 IGO, APHLIS Open Access) and source URL/DOI.
2. **PII Minimisation & Off-Chain Isolation**: Farmer personal details, bank/mobile-money accounts, private agreements, and raw uploaded documents remain strictly off-chain. Only opaque numeric IDs, SHA-256 digests, basis-point metrics, and public Stellar addresses (`G...`/`C...`) are anchored on Stellar.
3. **File Integrity**: Uploaded evidence files are stored off-chain with immutable SHA-256 digests verified on demand via `GET /api/attachments/{id}/verify`.
4. **No False Consensus**: Conflicting studies and claims are preserved explicitly (`counter_evidence` and `contradicts_claim_id`) rather than averaged into misleading global benchmarks.
5. **Dimensional Unit Consistency**: Measurements store both raw values/units and SI-normalised values (`kg`, `L`, `C`, `%`) with explicit calibration references.
6. **Immutable Financial & Audit History**: Audit logs are append-only; accounting ledger corrections must be recorded as explicit reversing journal entries (`POST /api/funding/{tx_id}/reverse`).
7. **Public Verification Portal Privacy**: `GET /api/public/verify/{digest}` exposes cryptographic integrity and on-chain status without leaking personally identifying farmer data or commercially sensitive pricing.
