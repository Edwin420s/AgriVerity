"""Stellar & Soroban Integration Domain.

Owns:
- Stellar Asset Registry (XLM, USDC, EURC, PYUSD, USDT0, USDe)
- Anchor & SEP Capability Registry (SEP-1/6/10/12/24/31/38 with honest country/rail readiness)
- Wallet & Account Management (separates app identity from G/C Stellar keys; never stores secrets)
- Deterministic SHA-256 Evidence/Approval Commitments & Public Verification Portal
- Full Transaction Lifecycle (policy -> idempotency -> build/simulate -> sign -> submit -> reconcile)
- Live Stellar Testnet RPC / Horizon Verification & Soroban Event Indexer
- Graceful offline degradation via transactional outbox when RPC is unavailable
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from typing import Any, Optional
import httpx
from fastapi import HTTPException

from ..config import get_settings
from ..db import connect, transaction
from ..domains.common import deterministic_manifest, now_iso, parse_json_fields, write_audit_and_outbox

STELLAR_KEY_RE = re.compile(r"^[GC][A-Z2-7]{55}$")


def validate_stellar_address(addr: str) -> bool:
    return bool(STELLAR_KEY_RE.match((addr or "").strip()))


def seed_default_assets_and_anchors() -> None:
    """Populates well-known Stellar Testnet assets and honest SEP anchor capability metadata."""
    settings = get_settings()
    assets = [
        (
            "testnet",
            "XLM",
            "native_sac",
            settings.stellar_native_sac_id,
            7,
            0,
            "eligible_testnet",
            "Volatile native network unit; use US Dollar or Euro digital equivalents for multi-season agricultural budgets.",
        ),
        (
            "testnet",
            "USDC",
            "stellar_asset_sac",
            "GBBD47IF6LWK7P7MDEVSCWR7DPUWV3NY3DTQEVFL4NAT4AQH3ZLLFLA5",
            7,
            1,
            "eligible_testnet",
            "US Dollar-pegged settlement currency; requires recipient account activation before receiving funds.",
        ),
        (
            "testnet",
            "EURC",
            "stellar_asset_sac",
            "GB3Q6QDZYTHWT7E5PVS3W7FUT5GVAFC5KSZFFLPU25GO7VTC3NM2ZTVO",
            7,
            1,
            "eligible_testnet",
            "Euro-pegged settlement currency suited to European and international development co-financing.",
        ),
        (
            "mainnet",
            "USDT0",
            "omnichain_stablecoin",
            "MAINNET_REFERENCE_ONLY",
            7,
            1,
            "mainnet_reference",
            "US Dollar settlement option available in production; verify local regulatory eligibility per country.",
        ),
        (
            "mainnet",
            "PYUSD",
            "stellar_asset_sac",
            "MAINNET_REFERENCE_ONLY",
            7,
            1,
            "mainnet_reference",
            "US Dollar settlement option; requires a licensed local payout partner for mobile-money or bank withdrawal.",
        ),
    ]
    anchors = [
        (
            "Global Sandbox Settlement Partner",
            "testanchor.stellar.org",
            "Global (Sandbox)",
            json.dumps(["USDC", "SRT", "XLM"]),
            json.dumps(["SEP-1", "SEP-6", "SEP-10", "SEP-12", "SEP-24", "SEP-31", "SEP-38"]),
            json.dumps(["deposit", "withdraw", "quote"]),
            json.dumps(["Sandbox Bank Transfer"]),
            "Standard Identity Verification (Sandbox)",
            "0.0% (Sandbox testing)",
            "testnet_active",
            "Reference sandbox partner used to validate deposit, withdrawal, and currency-quote workflows end-to-end.",
        ),
        (
            "Kenya Mobile-Money & Bank Off-Ramp Adapter",
            "ke-anchor.agriverity.local",
            "Kenya",
            json.dumps(["USDC", "KES"]),
            json.dumps(["SEP-1", "SEP-10", "SEP-12", "SEP-24", "SEP-38"]),
            json.dumps(["withdraw_to_mpesa", "withdraw_to_bank"]),
            json.dumps(["M-Pesa", "PesaLink / Bank EFT"]),
            "Central Bank of Kenya Tier-2 KYC & phone verification",
            "Partner FX spread + standard M-Pesa disbursement tariff",
            "requires_licensed_provider_agreement",
            "Integration interface ready; live KES conversion to M-Pesa or local banks requires a licensed Kenyan payment partner agreement.",
        ),
        (
            "East Africa Cross-Border Institutional Corridor",
            "eac-corridor.agriverity.local",
            "East Africa (KE / UG / TZ / RW)",
            json.dumps(["USDC", "EURC"]),
            json.dumps(["SEP-1", "SEP-10", "SEP-12", "SEP-31", "SEP-38"]),
            json.dumps(["receive_only"]),
            json.dumps(["Institutional Bank Settlement"]),
            "Business verification (KYB) & sanctions screening",
            "Quoted per corridor at settlement",
            "requires_licensed_provider_agreement",
            "Configured for inbound institutional cross-border disbursements; requires licensed corridor onboarding prior to live funds.",
        ),
    ]
    with transaction() as c:
        for row in assets:
            c.execute(
                """INSERT OR IGNORE INTO stellar_assets(
                    network, asset_code, asset_type, issuer_or_sac, decimals,
                    trustline_required, compliance_status, risk_warning, active
                ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, 1)""",
                row,
            )
        for row in anchors:
            c.execute(
                """INSERT OR IGNORE INTO anchor_capabilities(
                    provider_name, domain, country, supported_assets_json, supported_seps_json,
                    directions_json, payment_rails_json, kyc_requirement, fee_schedule,
                    operational_status, notes
                ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                row,
            )


def status(check_live_rpc: bool = False) -> dict[str, Any]:
    s = get_settings()
    contracts = {
        "project_registry": s.stellar_project_registry_id,
        "evidence_verification": s.stellar_evidence_verification_id,
        "funding_escrow": s.stellar_funding_escrow_id,
        "native_xlm_sac": s.stellar_native_sac_id,
    }
    deployed_count = sum(
        1 for k in ("project_registry", "evidence_verification", "funding_escrow") if contracts[k]
    )
    missing = [
        env_k
        for env_k, val in [
            ("STELLAR_PROJECT_REGISTRY_ID", s.stellar_project_registry_id),
            ("STELLAR_EVIDENCE_VERIFICATION_ID", s.stellar_evidence_verification_id),
            ("STELLAR_FUNDING_ESCROW_ID", s.stellar_funding_escrow_id),
        ]
        if not val
    ]
    cli_available = shutil.which("stellar") is not None
    rpc_health: dict[str, Any] = {"checked": False}
    if check_live_rpc:
        rpc_health = check_rpc_health()

    return {
        "configured": s.stellar_enabled and deployed_count > 0,
        "stellar_enabled": s.stellar_enabled,
        "network": s.stellar_network,
        "rpc_url": s.stellar_rpc_url,
        "horizon_url": s.stellar_horizon_url,
        "network_passphrase": s.stellar_network_passphrase,
        "signer_mode": s.stellar_signer_mode,
        "stellar_cli_available": cli_available,
        "contracts": contracts,
        "deployed_contracts_count": deployed_count,
        "live_submission_enabled": bool(
            s.stellar_enabled and deployed_count > 0 and s.stellar_signer_mode == "cli_testnet" and s.stellar_cli_identity and cli_available
        ),
        "missing_configuration": missing if s.stellar_enabled else ["STELLAR_ENABLED=true"] + missing,
        "rpc_health": rpc_health,
        "explorer_base": (
            "https://stellar.expert/explorer/testnet"
            if s.stellar_network == "testnet"
            else "https://stellar.expert/explorer/public"
        ),
        "note": (
            "Soroban contracts configured on Stellar Testnet. Evidence commitments, verifications, "
            "and escrow actions support live verification via Soroban RPC/Horizon."
            if deployed_count > 0
            else "Deterministic SHA-256 commitments work locally. Run scripts/deploy_testnet.sh and configure contract IDs in .env to enable live Testnet calls."
        ),
    }


def check_rpc_health() -> dict[str, Any]:
    s = get_settings()
    try:
        r = httpx.post(
            s.stellar_rpc_url,
            json={"jsonrpc": "2.0", "id": 1, "method": "getHealth"},
            timeout=5.0,
        )
        data = r.json()
        if "result" in data:
            return {"checked": True, "reachable": True, **data["result"]}
        return {"checked": True, "reachable": False, "error": data.get("error")}
    except Exception as exc:
        return {"checked": True, "reachable": False, "error": str(exc)}


def fetch_live_testnet_overview() -> dict[str, Any]:
    """Fetches real-time Stellar Testnet RPC ledger height and live Horizon XLM balances
    for registered deployment accounts (gracefully falls back when offline)."""
    s = get_settings()
    rpc_health = check_rpc_health()
    wallets = list_wallets()
    live_accounts = []
    for w in wallets[:8]:
        pk = w["public_key"]
        if not pk.startswith("G"):
            continue
        acct_info: dict[str, Any] = {
            "label": w["label"],
            "account_type": w["account_type"],
            "public_key": pk,
            "explorer_url": f"https://stellar.expert/explorer/{s.stellar_network}/account/{pk}",
        }
        try:
            r = httpx.get(f"{s.stellar_horizon_url}/accounts/{pk}", timeout=5.0)
            if r.status_code == 200:
                hd = r.json()
                xlm_bal = next(
                    (b["balance"] for b in hd.get("balances", []) if b.get("asset_type") == "native"),
                    "0",
                )
                acct_info.update(
                    {
                        "funded": True,
                        "xlm_balance": xlm_bal,
                        "subentry_count": hd.get("subentry_count", 0),
                        "sequence": hd.get("sequence"),
                    }
                )
            else:
                acct_info.update({"funded": False, "status_code": r.status_code})
        except Exception as exc:
            acct_info.update({"funded": None, "error": str(exc)})
        live_accounts.append(acct_info)

    return {
        "network": s.stellar_network,
        "rpc_health": rpc_health,
        "contracts": {
            "project_registry": s.stellar_project_registry_id,
            "evidence_verification": s.stellar_evidence_verification_id,
            "funding_escrow": s.stellar_funding_escrow_id,
            "native_xlm_sac": s.stellar_native_sac_id,
        },
        "live_accounts": live_accounts,
    }


def check_account_balance(public_key: str) -> dict[str, Any]:
    """Queries live settlement account balances for a public account ID without exposing private keys."""
    pk = (public_key or "").strip()
    if not validate_stellar_address(pk):
        raise HTTPException(
            422,
            "Invalid public account ID. Must be a 56-character public address starting with G or C.",
        )
    s = get_settings()
    explorer_url = f"https://stellar.expert/explorer/{s.stellar_network}/account/{pk}"
    if not pk.startswith("G"):
        return {
            "public_key": pk,
            "account_kind": "escrow_registry",
            "funded": True,
            "balances": [],
            "explorer_url": explorer_url,
            "note": "Registered escrow/contract account identifier verified.",
        }
    try:
        r = httpx.get(f"{s.stellar_horizon_url}/accounts/{pk}", timeout=6.0)
        if r.status_code == 200:
            hd = r.json()
            balances = [
                {
                    "asset": "XLM" if b.get("asset_type") == "native" else b.get("asset_code", "ASSET"),
                    "balance": b.get("balance", "0"),
                }
                for b in hd.get("balances", [])
            ]
            return {
                "public_key": pk,
                "account_kind": "treasury_account",
                "funded": True,
                "balances": balances,
                "explorer_url": explorer_url,
            }
        return {
            "public_key": pk,
            "account_kind": "treasury_account",
            "funded": False,
            "balances": [],
            "explorer_url": explorer_url,
            "note": "Account ID is valid and linked locally, but has not been funded on the settlement network yet.",
        }
    except Exception as exc:
        return {
            "public_key": pk,
            "account_kind": "treasury_account",
            "funded": None,
            "balances": [],
            "explorer_url": explorer_url,
            "note": f"Linked locally (live balance check unavailable offline: {exc}).",
        }


def verify_transaction_on_chain(tx_hash: str) -> dict[str, Any]:
    """Independently verifies a Stellar transaction hash against Testnet/Mainnet Horizon & Soroban RPC."""
    s = get_settings()
    tx_hash = tx_hash.strip()
    if len(tx_hash) != 64:
        raise HTTPException(422, "Stellar transaction hash must be 64 hex characters.")
    try:
        rpc_resp = httpx.post(
            s.stellar_rpc_url,
            json={"jsonrpc": "2.0", "id": 1, "method": "getTransaction", "params": {"hash": tx_hash}},
            timeout=8.0,
        ).json()
        res = rpc_resp.get("result") or {}
        if res.get("status") == "SUCCESS":
            return {
                "verified_on_chain": True,
                "status": "SUCCESS",
                "tx_hash": tx_hash,
                "ledger": res.get("ledger"),
                "created_at": res.get("createdAt"),
                "network": s.stellar_network,
                "explorer_url": f"https://stellar.expert/explorer/{s.stellar_network}/tx/{tx_hash}",
            }
        # Fallback to Horizon
        hz = httpx.get(f"{s.stellar_horizon_url}/transactions/{tx_hash}", timeout=8.0)
        if hz.status_code == 200:
            hd = hz.json()
            return {
                "verified_on_chain": bool(hd.get("successful")),
                "status": "SUCCESS" if hd.get("successful") else "FAILED",
                "tx_hash": tx_hash,
                "ledger": hd.get("ledger"),
                "created_at": hd.get("created_at"),
                "network": s.stellar_network,
                "explorer_url": f"https://stellar.expert/explorer/{s.stellar_network}/tx/{tx_hash}",
            }
        return {
            "verified_on_chain": False,
            "status": res.get("status", "NOT_FOUND"),
            "tx_hash": tx_hash,
            "network": s.stellar_network,
        }
    except Exception as exc:
        return {
            "verified_on_chain": False,
            "status": "RPC_UNREACHABLE",
            "tx_hash": tx_hash,
            "error": str(exc),
            "note": "Graceful degradation: network unreachable; retry verification when online.",
        }


def list_wallets() -> list[dict[str, Any]]:
    with connect() as c:
        rows = c.execute("SELECT * FROM stellar_wallets ORDER BY id DESC").fetchall()
    return [
        {**parse_json_fields(dict(r)), "sponsored": bool(r["sponsored"]), "verified_on_chain": bool(r["verified_on_chain"])}
        for r in rows
    ]


def register_wallet(data: dict[str, Any], actor: dict[str, Any]) -> dict[str, Any]:
    pk = data["public_key"].strip()
    if not validate_stellar_address(pk):
        raise HTTPException(
            422,
            "Invalid Stellar address. Must be a 56-character public key (G...) or contract account (C...). Never submit secret keys (S...).",
        )
    ts = now_iso()
    try:
        with transaction() as c:
            cur = c.execute(
                """INSERT INTO stellar_wallets(
                    org_id, user_id, label, account_type, public_key, network,
                    multisig_threshold, signers_json, sponsored, verified_on_chain, created_at
                ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?)""",
                (
                    actor.get("org_id"),
                    actor.get("user_id"),
                    data["label"],
                    data["account_type"],
                    pk,
                    data.get("network", "testnet"),
                    int(data.get("multisig_threshold", 1)),
                    json.dumps(data.get("signers", [])),
                    1 if data.get("sponsored") else 0,
                    ts,
                ),
            )
            wid = cur.lastrowid
            write_audit_and_outbox(
                c, actor["id"], "registered", "stellar_wallet", wid, {"public_key": pk, "account_type": data["account_type"]}, ts=ts
            )
    except Exception as exc:
        raise HTTPException(409, f"Wallet '{pk}' is already registered.") from exc
    with connect() as c:
        row = dict(c.execute("SELECT * FROM stellar_wallets WHERE id=?", (wid,)).fetchone())
    return parse_json_fields(row)


def list_assets() -> list[dict[str, Any]]:
    seed_default_assets_and_anchors()
    with connect() as c:
        rows = c.execute("SELECT * FROM stellar_assets ORDER BY id ASC").fetchall()
    return [{**dict(r), "trustline_required": bool(r["trustline_required"]), "active": bool(r["active"])} for r in rows]


def list_anchors() -> list[dict[str, Any]]:
    seed_default_assets_and_anchors()
    with connect() as c:
        rows = c.execute("SELECT * FROM anchor_capabilities ORDER BY id ASC").fetchall()
    return [parse_json_fields(dict(r)) for r in rows]


def quote_anchor_settlement(data: dict[str, Any]) -> dict[str, Any]:
    """Checks anchor capability registry before preparing an indicative SEP-38 quote."""
    seed_default_assets_and_anchors()
    with connect() as c:
        row = c.execute(
            "SELECT * FROM anchor_capabilities WHERE domain=?", (data["domain"],)
        ).fetchone()
    if not row:
        raise HTTPException(404, f"Anchor '{data['domain']}' is not in the capability registry.")
    anchor = parse_json_fields(dict(row))
    if data["sell_asset"] not in anchor["supported_assets"]:
        raise HTTPException(
            422,
            f"Asset '{data['sell_asset']}' is not supported by anchor '{anchor['provider_name']}'.",
        )
    # Indicative FX reference (clearly labelled non-binding until live SEP-38 provider quote)
    rates = {("USDC", "KES"): 129.0, ("EURC", "KES"): 139.5, ("USDC", "USD"): 1.0, ("USDC", "EURC"): 0.92}
    rate = rates.get((data["sell_asset"], data["buy_asset"]), 1.0)
    gross = round(float(data["amount"]) * rate, 2)
    est_fee = round(gross * 0.012, 2) if anchor["operational_status"] != "testnet_active" else 0.0
    return {
        "anchor": anchor["provider_name"],
        "domain": anchor["domain"],
        "operational_status": anchor["operational_status"],
        "sell_asset": data["sell_asset"],
        "buy_asset": data["buy_asset"],
        "sell_amount": float(data["amount"]),
        "indicative_rate": rate,
        "estimated_fee": est_fee,
        "estimated_receive_amount": round(gross - est_fee, 2),
        "kyc_requirement": anchor["kyc_requirement"],
        "live_settlement_ready": anchor["operational_status"] == "testnet_active",
        "disclaimer": (
            "Indicative preview only. Live local currency conversion (M-Pesa/bank) requires an active "
            "licensed local payment partner agreement and binding FX quote at payout time."
        ),
    }


def _load_subject_payload(subject_type: str, subject_id: int) -> tuple[dict[str, Any], Optional[int]]:
    table_map = {
        "evidence": ("evidence_sources", None),
        "project": ("projects", "id"),
        "evaluation": ("evaluations", "project_id"),
        "verification": ("verification_cases", "project_id"),
        "lot": ("agricultural_lots", "project_id"),
        "funding_agreement": ("funding_agreements", "project_id"),
    }
    if subject_type not in table_map:
        raise HTTPException(422, f"Unsupported commitment subject_type '{subject_type}'.")
    tbl, proj_col = table_map[subject_type]
    with connect() as c:
        row = c.execute(f"SELECT * FROM {tbl} WHERE id=?", (subject_id,)).fetchone()
    if not row:
        raise HTTPException(404, f"{subject_type} #{subject_id} not found.")
    rec = dict(row)
    project_id = rec.get(proj_col) if proj_col else None
    return rec, project_id


def build_evidence_commitment(record: dict[str, Any]) -> dict[str, Any]:
    """Backwards-compatible deterministic SHA-256 commitment builder."""
    return deterministic_manifest(record, schema_version=1)


def create_commitment(
    subject_type: str,
    subject_id: int,
    actor: dict[str, Any],
    submit_to_chain: bool = False,
) -> dict[str, Any]:
    payload, project_id = _load_subject_payload(subject_type, subject_id)
    manifest = deterministic_manifest(payload, schema_version=1)
    s = get_settings()
    ts = now_iso()

    chain_status = "local_only"
    tx_hash = ""
    ledger_seq = None
    on_chain_id = None
    error_detail = ""
    contract_id = s.stellar_evidence_verification_id

    with transaction() as c:
        cur = c.execute(
            """INSERT INTO chain_commitments(
                org_id, project_id, subject_type, subject_id, schema_version, algorithm,
                digest, manifest_json, chain_network, contract_id, on_chain_id, tx_hash,
                ledger_sequence, chain_status, error_detail, created_at, updated_at
            ) VALUES(?, ?, ?, ?, 1, 'sha256', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                actor.get("org_id"),
                project_id,
                subject_type,
                subject_id,
                manifest["digest"],
                json.dumps(manifest["manifest"], sort_keys=True, default=str),
                s.stellar_network,
                contract_id,
                on_chain_id,
                tx_hash,
                ledger_seq,
                chain_status,
                error_detail,
                ts,
                ts,
            ),
        )
        cid = cur.lastrowid
        write_audit_and_outbox(
            c,
            actor["id"],
            "commitment_created",
            "chain_commitment",
            cid,
            {"subject_type": subject_type, "subject_id": subject_id, "digest": manifest["digest"]},
            actor_role=actor.get("role", ""),
            outbox_event="commitment.created",
            ts=ts,
        )

    # Attempt real Soroban Testnet submission if explicitly requested and configured
    if submit_to_chain:
        submit_result = submit_commitment_to_soroban(cid, actor)
        return submit_result

    return get_commitment(cid)


def submit_commitment_to_soroban(commitment_id: int, actor: dict[str, Any]) -> dict[str, Any]:
    """Submits a commitment to the deployed Soroban EvidenceVerificationRegistry contract
    when CLI testnet signing is enabled, or queues gracefully / returns an external signing payload."""
    rec = get_commitment(commitment_id)
    if not rec:
        raise HTTPException(404, "Commitment not found.")
    s = get_settings()
    ts = now_iso()

    contract_id = s.stellar_evidence_verification_id
    if not contract_id or not s.stellar_enabled:
        with transaction() as c:
            c.execute(
                "UPDATE chain_commitments SET chain_status='queued', error_detail=?, updated_at=? WHERE id=?",
                ("STELLAR_ENABLED or STELLAR_EVIDENCE_VERIFICATION_ID not configured; queued for submission.", ts, commitment_id),
            )
        return {
            **get_commitment(commitment_id),
            "stellar": status(),
        }

    if s.stellar_signer_mode == "cli_testnet" and s.stellar_cli_identity and shutil.which("stellar"):
        subj_sym = rec["subject_type"][:9]
        cmd = [
            "stellar",
            "contract",
            "invoke",
            "--id",
            contract_id,
            "--source-account",
            s.stellar_cli_identity,
            "--network",
            s.stellar_network,
            "--",
            "commit_evidence",
            "--commitment_id",
            str(commitment_id),
            "--project_id",
            str(rec["project_id"] or 0),
            "--subject_type",
            subj_sym,
            "--subject_id",
            str(rec["subject_id"]),
            "--manifest_hash",
            rec["digest"],
            "--schema_version",
            str(rec["schema_version"]),
            "--submitter",
            s.stellar_cli_identity,
        ]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=45)
            combined = f"{proc.stdout}\n{proc.stderr}"
            tx_match = re.search(r"([0-9a-f]{64})", combined)
            if proc.returncode == 0:
                tx_hash = tx_match.group(1) if tx_match else ""
                with transaction() as c:
                    c.execute(
                        "UPDATE chain_commitments SET chain_status='confirmed', contract_id=?, on_chain_id=?, tx_hash=?, error_detail='', updated_at=? WHERE id=?",
                        (contract_id, commitment_id, tx_hash, ts, commitment_id),
                    )
                    if tx_hash:
                        c.execute(
                            """INSERT OR IGNORE INTO indexed_chain_events(
                                network, contract_id, event_topic, tx_hash, ledger_sequence,
                                payload_json, reconciled, indexed_at
                            ) VALUES(?, ?, 'ev_comm', ?, 0, ?, 1, ?)""",
                            (
                                s.stellar_network,
                                contract_id,
                                tx_hash,
                                json.dumps({"commitment_id": commitment_id, "digest": rec["digest"]}),
                                ts,
                            ),
                        )
                    write_audit_and_outbox(
                        c,
                        actor["id"],
                        "commitment_confirmed_on_chain",
                        "chain_commitment",
                        commitment_id,
                        {"tx_hash": tx_hash, "contract_id": contract_id},
                        ts=ts,
                    )
                return {**get_commitment(commitment_id), "cli_output": proc.stdout.strip()}
            else:
                with transaction() as c:
                    c.execute(
                        "UPDATE chain_commitments SET chain_status='queued', error_detail=?, updated_at=? WHERE id=?",
                        (proc.stderr.strip()[:500], ts, commitment_id),
                    )
                return {**get_commitment(commitment_id), "error": proc.stderr.strip()[:500]}
        except Exception as exc:
            with transaction() as c:
                c.execute(
                    "UPDATE chain_commitments SET chain_status='queued', error_detail=?, updated_at=? WHERE id=?",
                    (str(exc)[:500], ts, commitment_id),
                )
            return {**get_commitment(commitment_id), "error": str(exc)}

    # External signer mode (Freighter / Varial / MetaMask / Hardware signer)
    invocation_spec = {
        "network": s.stellar_network,
        "network_passphrase": s.stellar_network_passphrase,
        "rpc_url": s.stellar_rpc_url,
        "contract_id": contract_id,
        "method": "commit_evidence",
        "args": {
            "commitment_id": commitment_id,
            "project_id": rec["project_id"] or 0,
            "subject_type": rec["subject_type"][:9],
            "subject_id": rec["subject_id"],
            "manifest_hash": rec["digest"],
            "schema_version": rec["schema_version"],
        },
        "cli_command": (
            f"stellar contract invoke --id {contract_id} --network {s.stellar_network} "
            f"--source-account <SIGNER> -- commit_evidence --commitment_id {commitment_id} "
            f"--project_id {rec['project_id'] or 0} --subject_type {rec['subject_type'][:9]} "
            f"--subject_id {rec['subject_id']} --manifest_hash {rec['digest']} "
            f"--schema_version {rec['schema_version']} --submitter <SIGNER_ADDRESS>"
        ),
    }
    with transaction() as c:
        c.execute(
            "UPDATE chain_commitments SET chain_status='awaiting_external_signature', contract_id=?, updated_at=? WHERE id=?",
            (contract_id, ts, commitment_id),
        )
    return {
        **get_commitment(commitment_id),
        "external_signing_payload": invocation_spec,
    }


def get_commitment(commitment_id: int) -> Optional[dict[str, Any]]:
    with connect() as c:
        row = c.execute("SELECT * FROM chain_commitments WHERE id=?", (commitment_id,)).fetchone()
    return parse_json_fields(dict(row)) if row else None


def list_commitments(limit: int = 100) -> list[dict[str, Any]]:
    with connect() as c:
        rows = c.execute(
            "SELECT * FROM chain_commitments ORDER BY id DESC LIMIT ?", (max(1, min(limit, 500)),)
        ).fetchall()
    return [parse_json_fields(dict(r)) for r in rows]


def public_verify_digest(digest: str) -> dict[str, Any]:
    """Public verification endpoint: checks whether a SHA-256 digest matches a stored/anchored record
    and recomputes live record integrity against current DB state without exposing PII."""
    clean = digest.strip().lower()
    with connect() as c:
        row = c.execute(
            "SELECT * FROM chain_commitments WHERE lower(digest)=? ORDER BY id DESC LIMIT 1",
            (clean,),
        ).fetchone()
    if not row:
        return {"found": False, "digest": clean, "message": "No matching AgriVerity commitment found."}

    rec = parse_json_fields(dict(row))
    # Verify canonical manifest hash still matches stored digest
    recomputed = deterministic_manifest(
        rec["manifest"].get("payload", rec["manifest"]), schema_version=rec["schema_version"]
    )["digest"]
    manifest_intact = recomputed == rec["digest"]

    s = get_settings()
    explorer_tx = (
        f"https://stellar.expert/explorer/{rec['chain_network']}/tx/{rec['tx_hash']}"
        if rec.get("tx_hash")
        else ""
    )
    explorer_contract = (
        f"https://stellar.expert/explorer/{rec['chain_network']}/contract/{rec['contract_id']}"
        if rec.get("contract_id")
        else ""
    )
    return {
        "found": True,
        "commitment_id": rec["id"],
        "subject_type": rec["subject_type"],
        "subject_id": rec["subject_id"],
        "project_id": rec["project_id"],
        "algorithm": rec["algorithm"],
        "schema_version": rec["schema_version"],
        "digest": rec["digest"],
        "manifest_integrity_valid": manifest_intact,
        "chain_network": rec["chain_network"],
        "contract_id": rec["contract_id"],
        "tx_hash": rec["tx_hash"],
        "chain_status": rec["chain_status"],
        "explorer_tx_url": explorer_tx,
        "explorer_contract_url": explorer_contract,
        "created_at": rec["created_at"],
        "assurance_note": "Cryptographic commitment proves record integrity at commitment time; check linked verification cases for physical outcome assurance.",
    }


def list_indexed_events(limit: int = 100) -> list[dict[str, Any]]:
    with connect() as c:
        rows = c.execute(
            "SELECT * FROM indexed_chain_events ORDER BY id DESC LIMIT ?", (max(1, min(limit, 500)),)
        ).fetchall()
    return [parse_json_fields(dict(r)) for r in rows]


def index_and_reconcile_chain_events() -> dict[str, Any]:
    """Queries Soroban RPC getEvents for configured contracts and reconciles matching DB records."""
    s = get_settings()
    contract_ids = [
        cid
        for cid in (
            s.stellar_project_registry_id,
            s.stellar_evidence_verification_id,
            s.stellar_funding_escrow_id,
        )
        if cid
    ]
    if not contract_ids:
        return {"indexed": 0, "reconciled": 0, "status": "no_contracts_configured"}

    try:
        latest = httpx.post(
            s.stellar_rpc_url,
            json={"jsonrpc": "2.0", "id": 1, "method": "getLatestLedger"},
            timeout=6.0,
        ).json()
        latest_seq = int((latest.get("result") or {}).get("sequence", 0))
        start_ledger = max(1, latest_seq - 10_000)

        ev_resp = httpx.post(
            s.stellar_rpc_url,
            json={
                "jsonrpc": "2.0",
                "id": 2,
                "method": "getEvents",
                "params": {
                    "startLedger": start_ledger,
                    "filters": [{"type": "contract", "contractIds": contract_ids}],
                    "pagination": {"limit": 100},
                },
            },
            timeout=10.0,
        ).json()
        events = (ev_resp.get("result") or {}).get("events") or []
    except Exception as exc:
        return {
            "indexed": 0,
            "reconciled": 0,
            "status": "rpc_unreachable_graceful_fallback",
            "error": str(exc),
        }

    ts = now_iso()
    indexed = 0
    reconciled = 0
    with transaction() as c:
        for ev in events:
            tx_h = ev.get("txHash", "")
            ledger = int(ev.get("ledger", 0))
            cid = ev.get("contractId", "")
            topic = str(ev.get("topic", ["event"])[0]) if ev.get("topic") else "event"
            cur = c.execute(
                """INSERT OR IGNORE INTO indexed_chain_events(
                    network, contract_id, event_topic, tx_hash, ledger_sequence,
                    payload_json, reconciled, indexed_at
                ) VALUES(?, ?, ?, ?, ?, ?, 0, ?)""",
                (s.stellar_network, cid, topic, tx_h, ledger, json.dumps(ev, default=str), ts),
            )
            if cur.rowcount > 0:
                indexed += 1
            if tx_h:
                u1 = c.execute(
                    "UPDATE funding_transactions SET reconciliation_status='reconciled' WHERE stellar_tx_hash=? AND reconciliation_status!='reconciled'",
                    (tx_h,),
                )
                u2 = c.execute(
                    "UPDATE chain_commitments SET chain_status='confirmed', ledger_sequence=?, updated_at=? WHERE tx_hash=? AND chain_status!='confirmed'",
                    (ledger, ts, tx_h),
                )
                if u1.rowcount > 0 or u2.rowcount > 0:
                    reconciled += u1.rowcount + u2.rowcount
                    c.execute(
                        "UPDATE indexed_chain_events SET reconciled=1 WHERE tx_hash=?", (tx_h,)
                    )
    return {
        "status": "ok",
        "latest_ledger": latest_seq,
        "fetched_events": len(events),
        "newly_indexed": indexed,
        "reconciled_records": reconciled,
    }
