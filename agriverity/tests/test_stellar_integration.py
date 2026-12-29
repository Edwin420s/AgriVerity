"""Stellar/Soroban integration, wallet validation, asset/anchor capability & graceful fallback tests."""
from __future__ import annotations


def test_stellar_status_assets_anchors_and_quotes(client):
    st = client.get("/api/integrations/stellar")
    assert st.status_code == 200
    assert st.json()["network"] == "testnet"

    assets = client.get("/api/stellar/assets")
    assert assets.status_code == 200
    codes = {a["asset_code"] for a in assets.json()}
    assert {"XLM", "USDC", "EURC"}.issubset(codes)

    anchors = client.get("/api/stellar/anchors")
    assert anchors.status_code == 200
    assert len(anchors.json()) >= 2

    quote = client.post(
        "/api/stellar/anchors/quote",
        json={"domain": "ke-anchor.agriverity.local", "sell_asset": "USDC", "buy_asset": "KES", "amount": 500},
    )
    assert quote.status_code == 200
    assert quote.json()["live_settlement_ready"] is False
    assert quote.json()["estimated_receive_amount"] > 0


def test_wallet_rejects_secret_keys_and_accepts_public_keys(client):
    # Secret key (starts with S...) MUST be rejected!
    bad = client.post(
        "/api/stellar/wallets",
        json={
            "label": "Bad Secret Key",
            "account_type": "funder",
            "public_key": "SB" + "A" * 54,
        },
    )
    assert bad.status_code == 422

    # Valid G-address accepted
    good = client.post(
        "/api/stellar/wallets",
        json={
            "label": "Coop Testnet Treasury",
            "account_type": "cooperative_treasury",
            "public_key": "G" + "A" * 55,
            "multisig_threshold": 2,
        },
    )
    assert good.status_code == 200
    assert good.json()["public_key"] == "G" + "A" * 55


def test_commitment_queues_gracefully_when_stellar_disabled(client):
    ev = client.post("/api/evidence", json={"title": "Graceful Degrade Test", "evidence_class": "synthetic"}).json()
    cm = client.post(
        "/api/stellar/commitments",
        json={"subject_type": "evidence", "subject_id": ev["id"], "submit_to_chain": True},
    )
    assert cm.status_code == 200
    assert cm.json()["chain_status"] == "queued"
    assert len(cm.json()["digest"]) == 64
