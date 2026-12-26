# AgriVerity Soroban Smart Contract Suite

A modular, non-monolithic workspace of three Rust Soroban smart contracts built with `soroban-sdk = "23.5.3"` targeting `wasm32v1-none`.

## Contract Architecture & Separation of Responsibilities

1. **`project-registry` (`agriverity-project-registry`)**
   - Anchors agricultural intervention project metadata, policy versions & SHA-256 policy hashes, baseline/target loss basis points (`bps`), budgets, terminal-safe status transitions (`Planning -> Active -> Paused -> Completed/Cancelled`), emergency circuit-breaker (`set_paused`), and multi-party approver rosters.
   - No funds held.

2. **`evidence-verification` (`agriverity-evidence-verification`)**
   - Combines **EvidenceRegistry** and **VerificationRegistry** to minimize cross-contract overhead while maintaining strict authorization separation.
   - Stores immutable SHA-256 manifest commitments (`commit_evidence`) with public verification (`verify_manifest`).
   - Enforces accredited verifier authorization (`authorize_verifier` / `revoke_verifier`), **verifier independence** (`SelfVerificationForbidden`: submitter cannot verify their own evidence package), immutable rationale hashes, and immediate **dispute freezes** (`open_dispute` / `resolve_dispute`).

3. **`funding-escrow` (`agriverity-funding-escrow`)**
   - Combines **FundingVault**, **MilestoneEscrow**, **Graduated Results-Based Financing (RBF)**, **Cooperative Pooled Funding**, and **Atomic Batch Payouts** using real **Stellar Asset Contracts (SACs)** (`soroban_sdk::token::Client`).
   - Performs **cross-contract calls** to `EvidenceVerificationRegistry::get_verification` before releasing verified or RBF milestones.
   - Enforces:
     - Multi-party approval threshold (`approvals.len() >= approval_threshold`, no duplicate votes)
     - Verified non-disputed outcome required for linked milestones
     - Graduated RBF payout calculation: `0%` below `rbf_min_reduction_bps`, linear partial payout between `min` and `full`, `100%` at/above `rbf_full_reduction_bps`
     - Checks-effects-interactions pattern (mutates `released = true` prior to SAC transfer, preventing double release)
     - Proportional multi-contributor cooperative pool refunds after deadline or cancellation (`AlreadyRefunded` guard)
     - Atomic batch payouts (`execute_batch_payout`) capped by unspent escrow balance
     - Emergency pause (`set_paused`)

## Build & Test

```bash
# Run all Rust unit, adversarial, and cross-contract tests
cargo test --manifest-path contracts/Cargo.toml

# Compile optimized Soroban WASM binaries
cargo build --manifest-path contracts/Cargo.toml --target wasm32v1-none --release
```

## Security Notice

All contracts include explicit `#[contracterror]` error codes, `overflow-checks = true`, persistent/instance storage TTL extension (`extend_ttl`), `require_auth()` enforcement on every mutation, and adversarial tests. Before moving real institutional mainnet funds, obtain an independent smart-contract security audit and configure institutional multisig or Soroban smart-account signers.
