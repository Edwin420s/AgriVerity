#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WASM_DIR="$ROOT_DIR/contracts/target/wasm32v1-none/release"
OUT_JSON="$ROOT_DIR/testnet_deployment.json"
NATIVE_XLM_SAC="CDLZFC3SYJYDZT7K67VZ75HPJVIEUVNIXF47ZG2FB2RMQQVU2HHGCYSC"

echo "==> Checking compiled Soroban WASM binaries..."
for w in agriverity_project_registry.wasm agriverity_evidence_verification.wasm agriverity_funding_escrow.wasm; do
  if [[ ! -f "$WASM_DIR/$w" ]]; then
    echo "Building Soroban WASM contracts..."
    cargo build --manifest-path "$ROOT_DIR/contracts/Cargo.toml" --target wasm32v1-none --release --offline
    break
  fi
done

ensure_key() {
  local name="$1"
  if [[ ! -f "$HOME/.config/stellar/identity/$name.toml" ]]; then
    echo "==> Generating & funding Stellar Testnet key: $name"
    stellar keys generate "$name" --network testnet --fund
  else
    echo "==> Using existing Stellar Testnet key: $name"
  fi
}

ensure_key agriverity-admin
ensure_key agriverity-funder
ensure_key agriverity-verifier
ensure_key agriverity-coop

ADMIN_ADDR="$(stellar keys address agriverity-admin)"
FUNDER_ADDR="$(stellar keys address agriverity-funder)"
VERIFIER_ADDR="$(stellar keys address agriverity-verifier)"
COOP_ADDR="$(stellar keys address agriverity-coop)"

echo "Admin:    $ADMIN_ADDR"
echo "Funder:   $FUNDER_ADDR"
echo "Verifier: $VERIFIER_ADDR"
echo "Coop:     $COOP_ADDR"

if [[ -z "${PROJ_REG_ID:-}" ]]; then
  echo "==> Deploying ProjectRegistry to Stellar Testnet..."
  PROJ_REG_ID="$(stellar contract deploy \
    --wasm "$WASM_DIR/agriverity_project_registry.wasm" \
    --source-account agriverity-admin \
    --network testnet | tail -n 1 | tr -d '\r')"
fi
echo "ProjectRegistry ID: $PROJ_REG_ID"

if [[ -z "${EVID_VER_ID:-}" ]]; then
  echo "==> Deploying EvidenceVerificationRegistry to Stellar Testnet..."
  EVID_VER_ID="$(stellar contract deploy \
    --wasm "$WASM_DIR/agriverity_evidence_verification.wasm" \
    --source-account agriverity-admin \
    --network testnet | tail -n 1 | tr -d '\r')"
fi
echo "EvidenceVerificationRegistry ID: $EVID_VER_ID"

if [[ -z "${ESCROW_ID:-}" ]]; then
  echo "==> Deploying FundingEscrow to Stellar Testnet..."
  ESCROW_ID="$(stellar contract deploy \
    --wasm "$WASM_DIR/agriverity_funding_escrow.wasm" \
    --source-account agriverity-admin \
    --network testnet | tail -n 1 | tr -d '\r')"
fi
echo "FundingEscrow ID: $ESCROW_ID"

run_invoke() {
  local label="$1"
  shift
  echo "==> Invoking: $label"
  local out status=0
  out="$("$@" 2>&1)" || status=$?
  echo "$out"
  if [[ $status -ne 0 ]]; then
    exit $status
  fi
  local tx
  tx="$(echo "$out" | grep -Eo '[0-9a-f]{64}' | head -n 1 || true)"
  LAST_TX="$tx"
}

LAST_TX=""
TX_INIT_PROJ="${TX_INIT_PROJ:-}"
TX_INIT_EVID="${TX_INIT_EVID:-}"
TX_INIT_ESCROW="${TX_INIT_ESCROW:-}"
TX_REG_PROJ="${TX_REG_PROJ:-}"
TX_AUTH_VER="${TX_AUTH_VER:-}"
TX_COMMIT_EVID="${TX_COMMIT_EVID:-}"

POLICY_HASH="a1b2c3d4e5f60718293a4b5c6d7e8f90a1b2c3d4e5f60718293a4b5c6d7e8f90"
EVIDENCE_HASH="4f8e2c1a9b7d6e5f4a3b2c1d0e9f8a7b6c5d4e3f2a1b0c9d8e7f6a5b4c3d2e1f"
RATIONALE_HASH="9d8c7b6a5f4e3d2c1b0a9f8e7d6c5b4a3f2e1d0c9b8a7f6e5d4c3b2a1f0e9d8c"

if [[ "${SKIP_INIT:-false}" != "true" ]]; then
  run_invoke "ProjectRegistry.initialize" \
    stellar contract invoke --id "$PROJ_REG_ID" --source-account agriverity-admin --network testnet \
    -- initialize --admin "$ADMIN_ADDR"
  TX_INIT_PROJ="$LAST_TX"

  run_invoke "EvidenceVerificationRegistry.initialize" \
    stellar contract invoke --id "$EVID_VER_ID" --source-account agriverity-admin --network testnet \
    -- initialize --admin "$ADMIN_ADDR"
  TX_INIT_EVID="$LAST_TX"

  run_invoke "FundingEscrow.initialize" \
    stellar contract invoke --id "$ESCROW_ID" --source-account agriverity-admin --network testnet \
    -- initialize --admin "$ADMIN_ADDR" --verification_contract "$EVID_VER_ID"
  TX_INIT_ESCROW="$LAST_TX"

  run_invoke "ProjectRegistry.register_project (#1 Nakuru Maize)" \
    stellar contract invoke --id "$PROJ_REG_ID" --source-account agriverity-admin --network testnet \
    -- register_project --params "{\"baseline_loss_bps\":1850,\"budget_stroops\":\"1800000000\",\"commodity_code\":\"MAIZE\",\"country_code\":\"KEN\",\"funder\":\"$FUNDER_ADDR\",\"owner\":\"$COOP_ADDR\",\"policy_hash\":\"$POLICY_HASH\",\"policy_version\":1,\"project_id\":1,\"target_loss_bps\":800,\"verifier\":\"$VERIFIER_ADDR\"}"
  TX_REG_PROJ="$LAST_TX"

  run_invoke "EvidenceVerificationRegistry.authorize_verifier" \
    stellar contract invoke --id "$EVID_VER_ID" --source-account agriverity-admin --network testnet \
    -- authorize_verifier --verifier "$VERIFIER_ADDR" --accreditation_ref ISO17020
  TX_AUTH_VER="$LAST_TX"

  run_invoke "EvidenceVerificationRegistry.commit_evidence (#1)" \
    stellar contract invoke --id "$EVID_VER_ID" --source-account agriverity-coop --network testnet \
    -- commit_evidence --commitment_id 1 --project_id 1 --subject_type eval --subject_id 1 \
    --manifest_hash "$EVIDENCE_HASH" --schema_version 1 --submitter "$COOP_ADDR"
  TX_COMMIT_EVID="$LAST_TX"
fi

run_invoke "EvidenceVerificationRegistry.record_verification (Case #1 Approved: 1850->720 bps)" \
  stellar contract invoke --id "$EVID_VER_ID" --source-account agriverity-verifier --network testnet \
  -- record_verification --case_id 1 --project_id 1 --commitment_id 1 --verifier "$VERIFIER_ADDR" \
  --decision 1 --baseline_loss_bps 1850 --achieved_loss_bps 720 --rationale_hash "$RATIONALE_HASH"
TX_VERIFY_CASE="$LAST_TX"

run_invoke "FundingEscrow.create_agreement (#1 RBF + Coop Pool)" \
  stellar contract invoke --id "$ESCROW_ID" --source-account agriverity-funder --network testnet \
  -- create_agreement --params "{\"agreement_id\":1,\"approval_threshold\":2,\"deadline_ledger\":99999999,\"funder\":\"$FUNDER_ADDR\",\"implementer\":\"$COOP_ADDR\",\"project_id\":1,\"rbf_enabled\":true,\"rbf_full_reduction_bps\":1000,\"rbf_min_reduction_bps\":400,\"token\":\"$NATIVE_XLM_SAC\",\"total_budget\":\"100000000\"}"
TX_CREATE_AGR="$LAST_TX"

run_invoke "FundingEscrow.add_approver (Verifier co-signer)" \
  stellar contract invoke --id "$ESCROW_ID" --source-account agriverity-funder --network testnet \
  -- add_approver --agreement_id 1 --approver "$VERIFIER_ADDR"
TX_ADD_APPR="$LAST_TX"

run_invoke "FundingEscrow.fund_agreement (Funder deposits 7 XLM)" \
  stellar contract invoke --id "$ESCROW_ID" --source-account agriverity-funder --network testnet \
  -- fund_agreement --agreement_id 1 --contributor "$FUNDER_ADDR" --amount 70000000
TX_FUND_FUNDER="$LAST_TX"

run_invoke "FundingEscrow.fund_agreement (Coop contributes 3 XLM matching pool)" \
  stellar contract invoke --id "$ESCROW_ID" --source-account agriverity-coop --network testnet \
  -- fund_agreement --agreement_id 1 --contributor "$COOP_ADDR" --amount 30000000
TX_FUND_COOP="$LAST_TX"

run_invoke "FundingEscrow.add_milestone (#1 Verified RBF Milestone: 5 XLM)" \
  stellar contract invoke --id "$ESCROW_ID" --source-account agriverity-funder --network testnet \
  -- add_milestone --agreement_id 1 --milestone_id 1 --recipient "$COOP_ADDR" \
  --amount 50000000 --deadline_ledger 99999999 --verification_case_id 1 --is_rbf true
TX_ADD_MS="$LAST_TX"

run_invoke "FundingEscrow.approve_milestone (1/2 Funder approves)" \
  stellar contract invoke --id "$ESCROW_ID" --source-account agriverity-funder --network testnet \
  -- approve_milestone --agreement_id 1 --milestone_id 1 --approver "$FUNDER_ADDR"
TX_APPR_1="$LAST_TX"

run_invoke "FundingEscrow.approve_milestone (2/2 Verifier approves)" \
  stellar contract invoke --id "$ESCROW_ID" --source-account agriverity-verifier --network testnet \
  -- approve_milestone --agreement_id 1 --milestone_id 1 --approver "$VERIFIER_ADDR"
TX_APPR_2="$LAST_TX"

run_invoke "FundingEscrow.release_milestone (Cross-Contract Verified RBF Payout!)" \
  stellar contract invoke --id "$ESCROW_ID" --source-account agriverity-funder --network testnet \
  -- release_milestone --agreement_id 1 --milestone_id 1
TX_RELEASE="$LAST_TX"

cat > "$OUT_JSON" <<EOF
{
  "network": "testnet",
  "rpc_url": "https://soroban-testnet.stellar.org",
  "horizon_url": "https://horizon-testnet.stellar.org",
  "explorer_base": "https://stellar.expert/explorer/testnet",
  "accounts": {
    "admin": "$ADMIN_ADDR",
    "funder": "$FUNDER_ADDR",
    "verifier": "$VERIFIER_ADDR",
    "cooperative": "$COOP_ADDR"
  },
  "contracts": {
    "project_registry": "$PROJ_REG_ID",
    "evidence_verification": "$EVID_VER_ID",
    "funding_escrow": "$ESCROW_ID",
    "native_xlm_sac": "$NATIVE_XLM_SAC"
  },
  "transactions": {
    "init_project_registry": "$TX_INIT_PROJ",
    "init_evidence_verification": "$TX_INIT_EVID",
    "init_funding_escrow": "$TX_INIT_ESCROW",
    "register_project": "$TX_REG_PROJ",
    "authorize_verifier": "$TX_AUTH_VER",
    "commit_evidence": "$TX_COMMIT_EVID",
    "record_verification": "$TX_VERIFY_CASE",
    "create_agreement": "$TX_CREATE_AGR",
    "add_approver": "$TX_ADD_APPR",
    "fund_by_funder": "$TX_FUND_FUNDER",
    "fund_by_coop_pool": "$TX_FUND_COOP",
    "add_rbf_milestone": "$TX_ADD_MS",
    "approve_milestone_funder": "$TX_APPR_1",
    "approve_milestone_verifier": "$TX_APPR_2",
    "release_rbf_milestone": "$TX_RELEASE"
  }
}
EOF

echo "==> Saved verified deployment metadata to $OUT_JSON"
cat "$OUT_JSON"
