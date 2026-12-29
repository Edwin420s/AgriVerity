"""Unit and invariant tests for core analytical, economic, and cryptographic services."""
from __future__ import annotations

import pytest
from app.services import (
    compute_evaluation_metrics,
    compute_graduated_rbf_payout,
    evidence_manifest,
    loss_pct,
    normalize_unit,
)


def test_loss_percentage_and_validation():
    assert loss_pct(1000, 850) == 15.0
    assert loss_pct(500, 500) == 0.0
    assert loss_pct(500, 0) == 100.0
    with pytest.raises(ValueError):
        loss_pct(0, 0)
    with pytest.raises(ValueError):
        loss_pct(100, 101)
    with pytest.raises(ValueError):
        loss_pct(100, -5)


def test_dimensional_unit_normalization():
    assert normalize_unit(2.5, "tonnes") == (2500.0, "kg")
    assert normalize_unit(10, "bag_90kg") == (900.0, "kg")
    assert normalize_unit(68.0, "F") == (20.0, "C")
    assert normalize_unit(500, "ml") == (0.5, "L")


def test_manifest_is_deterministic():
    a = {"b": 2, "a": 1, "nested": {"z": True, "a": [1, 2]}}
    b = {"nested": {"a": [1, 2], "z": True}, "a": 1, "b": 2}
    assert evidence_manifest(a)["digest"] == evidence_manifest(b)["digest"]
    assert len(evidence_manifest(a)["digest"]) == 64


def test_difference_in_differences_and_economics():
    m = compute_evaluation_metrics(
        {
            "baseline_value": 20.0,
            "followup_value": 8.0,
            "control_baseline_value": 19.0,
            "control_followup_value": 18.0,
            "design": "difference_in_differences",
            "uncertainty_pct": 10.0,
            "additional_saleable_qty_kg": 10000,
            "realized_price_per_kg": 0.50,
            "intervention_capex": 2000,
            "annual_opex": 500,
        }
    )
    assert m["absolute_change"] == -12.0
    assert m["relative_change_pct"] == -60.0
    # Treated changed -12, control changed -1 => DiD = -11
    assert m["did_effect"] == -11.0
    assert m["ci_low"] == 7.2 and m["ci_high"] == 8.8
    assert m["revenue_recovered"] == 5000.0
    assert m["net_economic_benefit"] == 2500.0
    assert m["roi_pct"] == 100.0
    assert "base_case" in m["sensitivity"]


def test_graduated_rbf_payout_math():
    # Below min threshold (300 < 400 bps) => ineligible
    below = compute_graduated_rbf_payout(10000, 1800, 1500, 400, 1000)
    assert below["eligible"] is False
    assert below["payout_amount"] == 0.0

    # Partial graduated (600 / 1000 = 60%) => 6000
    partial = compute_graduated_rbf_payout(10000, 1800, 1200, 400, 1000)
    assert partial["eligible"] is True
    assert partial["payout_amount"] == 6000.0

    # At or above full target (1200 >= 1000) => 100% = 10000
    full = compute_graduated_rbf_payout(10000, 1800, 600, 400, 1000)
    assert full["eligible"] is True
    assert full["payout_amount"] == 10000.0
