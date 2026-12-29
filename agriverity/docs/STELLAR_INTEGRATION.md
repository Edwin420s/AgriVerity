# Stellar & Soroban Integration Specification + Live Testnet Proof

## 1. Role of Stellar in AgriVerity

Stellar is the **financial settlement, programmable funding, multi-party approval, and cryptographic evidence-integrity layer** of AgriVerity. Agricultural operational records (PII, raw files, telemetry, budgets, case files) remain off-chain in the relational database; Stellar anchors commitments, enforces accredited independent verification, and executes non-custodial Stellar Asset Contract (SAC) escrow & graduated Results-Based Financing (RBF) disbursements.

## 2. Live Stellar Testnet Deployment (Verified December 26, 2026)

All three modular Rust Soroban contracts (`soroban-sdk = "23.5.3"`, target `wasm32v1-none`) are deployed, initialized, and verified end-to-end on **Stellar Testnet** (`Test SDF Network ; September 2015`):

### Deployed Soroban Contract IDs

| Contract | Stellar Testnet Contract ID | Explorer Link |
|---|---|---|
| **ProjectRegistry** | `CCAFVUFIBP3J2FBSXLLABCSZDQOLN2CKYQLD4UBUYIACIUSQMPB25VRI` | [View on Stellar Expert](https://stellar.expert/explorer/testnet/contract/CCAFVUFIBP3J2FBSXLLABCSZDQOLN2CKYQLD4UBUYIACIUSQMPB25VRI) |
| **EvidenceVerificationRegistry** | `CCBMITRWFER6CIRXRCKP3RYIMCVHS5N77JVVVHAXLM5EIYCLT4EVKAXU` | [View on Stellar Expert](https://stellar.expert/explorer/testnet/contract/CCBMITRWFER6CIRXRCKP3RYIMCVHS5N77JVVVHAXLM5EIYCLT4EVKAXU) |
| **FundingEscrow** (Escrow + RBF + Cooperative Pool + Batch Payout) | `CDCVWID4FFPJYI5YW32JUDQ7WRVSHKBSYPG5Y7L2PSKRTFWQXHYXMDTN` | [View on Stellar Expert](https://stellar.expert/explorer/testnet/contract/CDCVWID4FFPJYI5YW32JUDQ7WRVSHKBSYPG5Y7L2PSKRTFWQXHYXMDTN) |
| **Native XLM SAC** (Escrow settlement asset) | `CDLZFC3SYJYDZT7K67VZ75HPJVIEUVNIXF47ZG2FB2RMQQVU2HHGCYSC` | [View on Stellar Expert](https://stellar.expert/explorer/testnet/contract/CDLZFC3SYJYDZT7K67VZ75HPJVIEUVNIXF47ZG2FB2RMQQVU2HHGCYSC) |

### Live End-to-End Testnet Transaction Hashes

| Step | On-Chain Operation | Confirmed Testnet Transaction Hash |
|---|---|---|
| 1 | Deploy `ProjectRegistry` | [`4bcd59eccf6ae67c12b913dad3141afa5383c2e09d95cc246b37eaa71a11af2f`](https://stellar.expert/explorer/testnet/tx/4bcd59eccf6ae67c12b913dad3141afa5383c2e09d95cc246b37eaa71a11af2f) |
| 2 | Deploy `EvidenceVerificationRegistry` | [`513e59f282040b28db694df65118b6585d7bf0d68a51da6afc60369b50c96905`](https://stellar.expert/explorer/testnet/tx/513e59f282040b28db694df65118b6585d7bf0d68a51da6afc60369b50c96905) |
| 3 | Deploy `FundingEscrow` | [`8eaed1a63f5ca8134cd32a1ea901649645e8f203e7277fa0533891736d750920`](https://stellar.expert/explorer/testnet/tx/8eaed1a63f5ca8134cd32a1ea901649645e8f203e7277fa0533891736d750920) |
| 4 | `ProjectRegistry.initialize` | [`b84a952abffce3eaa92e3e14f2e556ba7c7d4dead7b1ea03dc234695ed649230`](https://stellar.expert/explorer/testnet/tx/b84a952abffce3eaa92e3e14f2e556ba7c7d4dead7b1ea03dc234695ed649230) |
| 5 | `EvidenceVerificationRegistry.initialize` | [`1142e6c2987c5ae201d21bcc64b056b573593ea055f545288ea9ae3a92a053be`](https://stellar.expert/explorer/testnet/tx/1142e6c2987c5ae201d21bcc64b056b573593ea055f545288ea9ae3a92a053be) |
| 6 | `FundingEscrow.initialize` (wired to Verification Registry) | [`31f371b6239888e706451325f3182717813da68c387857c918f866c9b7ad0cf3`](https://stellar.expert/explorer/testnet/tx/31f371b6239888e706451325f3182717813da68c387857c918f866c9b7ad0cf3) |
| 7 | `ProjectRegistry.register_project` (Project #1: Nakuru Maize) | [`9bcc5d4a5219b1cf84cb76499cb12c18f2a31ac679622d14eddf9459318dc01f`](https://stellar.expert/explorer/testnet/tx/9bcc5d4a5219b1cf84cb76499cb12c18f2a31ac679622d14eddf9459318dc01f) |
| 8 | `EvidenceVerificationRegistry.authorize_verifier` (ISO-17020) | [`4ae7f57c13fc2bc9dc9b12ef4b7503bc9c6692ef4b872373fe0905f6b9c245ef`](https://stellar.expert/explorer/testnet/tx/4ae7f57c13fc2bc9dc9b12ef4b7503bc9c6692ef4b872373fe0905f6b9c245ef) |
| 9 | `EvidenceVerificationRegistry.commit_evidence` (SHA-256 manifest) | [`be50f6f478cc2180c8822016a0a53f71c7dca7f00488d404f2b2861663db820c`](https://stellar.expert/explorer/testnet/tx/be50f6f478cc2180c8822016a0a53f71c7dca7f00488d404f2b2861663db820c) |
| 10 | `EvidenceVerificationRegistry.record_verification` (Approved: 1850→720 bps) | [`4e8cf2686da2e9ea9accd3cfc021b3c3ba8a87d94618e85339f227ebe2d350ca`](https://stellar.expert/explorer/testnet/tx/4e8cf2686da2e9ea9accd3cfc021b3c3ba8a87d94618e85339f227ebe2d350ca) |
| 11 | `FundingEscrow.create_agreement` (2-of-2 approvals, RBF 400–1000 bps) | [`7f813456844f227a41a1a1b0d50811ae131134d6821236fb8affb2453d9c79fa`](https://stellar.expert/explorer/testnet/tx/7f813456844f227a41a1a1b0d50811ae131134d6821236fb8affb2453d9c79fa) |
| 12 | `FundingEscrow.add_approver` (Add Independent Verifier co-signer) | [`35c5cefd20fec536e8af61bc105c7e9985adf204fd4192eaaa8b7452f7cf5437`](https://stellar.expert/explorer/testnet/tx/35c5cefd20fec536e8af61bc105c7e9985adf204fd4192eaaa8b7452f7cf5437) |
| 13 | `FundingEscrow.fund_agreement` (Funder deposits 7 XLM via SAC) | [`54ffbf0dce37949ebe66f9d264ae5b4544eeb02f204dca804e6aea71e9aebdb9`](https://stellar.expert/explorer/testnet/tx/54ffbf0dce37949ebe66f9d264ae5b4544eeb02f204dca804e6aea71e9aebdb9) |
| 14 | `FundingEscrow.fund_agreement` (Cooperative pool matches 3 XLM via SAC) | [`65c9f368fd63b78b8c3c85cd3614540b6f41653e119d13b59d2cf95fb4130084`](https://stellar.expert/explorer/testnet/tx/65c9f368fd63b78b8c3c85cd3614540b6f41653e119d13b59d2cf95fb4130084) |
| 15 | `FundingEscrow.add_milestone` (Verified RBF Milestone: 5 XLM) | [`6eeb283cc01d6bd62e4a72f7fee03c05ed1a3117735d4df7ec1c635349bf5a4f`](https://stellar.expert/explorer/testnet/tx/6eeb283cc01d6bd62e4a72f7fee03c05ed1a3117735d4df7ec1c635349bf5a4f) |
| 16 | `FundingEscrow.approve_milestone` (1/2 Funder signature) | [`da6e355d629c7fe3d64724e4aa3ed404a28cd95e84ad1b2d886d38c14f1c72a4`](https://stellar.expert/explorer/testnet/tx/da6e355d629c7fe3d64724e4aa3ed404a28cd95e84ad1b2d886d38c14f1c72a4) |
| 17 | `FundingEscrow.approve_milestone` (2/2 Independent Verifier signature) | [`f3efac242a3819b06ac37b81748ea4d0363e63e66d110f1303716d8d271dd712`](https://stellar.expert/explorer/testnet/tx/f3efac242a3819b06ac37b81748ea4d0363e63e66d110f1303716d8d271dd712) |
| 18 | `FundingEscrow.release_milestone` (**Cross-contract verified RBF payout: 5 XLM transferred to Cooperative!**) | [`620dc45f12b1e3bf8fafef89647a875152af46654aff07ab627d67f892659f1a`](https://stellar.expert/explorer/testnet/tx/620dc45f12b1e3bf8fafef89647a875152af46654aff07ab627d67f892659f1a) |

## 3. Asset & SEP Anchor Registry

AgriVerity tracks supported Stellar assets (`XLM`, `USDC`, `EURC`, `USDT0`, `PYUSD`) with issuer/SAC validation, trustline flags, and risk warnings, plus a SEP Anchor Capability Registry (`SEP-1`, `SEP-6`, `SEP-10`, `SEP-12`, `SEP-24`, `SEP-31` receive-only, `SEP-38` indicative quotes).

> **Honest Financial Boundary:** Live local fiat off-ramps (such as Kenya M-Pesa B2C or commercial bank rails) require a licensed anchor/PSP commercial agreement and KYC/AML compliance. AgriVerity provides the complete adapter, capability matrix, and FX/fee accounting schema without simulating regulated fiat settlement as live.

## 4. Reproducing Deployment on Stellar Testnet

```bash
cargo test --manifest-path contracts/Cargo.toml
cargo build --manifest-path contracts/Cargo.toml --target wasm32v1-none --release
./scripts/deploy_testnet.sh
```
