"""Backwards-compatible service helper exports bridging legacy tests and domain modules."""
from __future__ import annotations

from .domains.analytics import dashboard_overview as dashboard
from .domains.common import (
    deterministic_manifest,
    loss_pct,
    normalize_unit,
    now_iso as now,
)
from .domains.evaluation import compute_evaluation_metrics
from .domains.finance import compute_graduated_rbf_payout


def evidence_manifest(evidence: dict) -> dict:
    """Produces a deterministic SHA-256 digest of a canonical JSON manifest."""
    return deterministic_manifest(evidence, schema_version=1)


__all__ = [
    "now",
    "loss_pct",
    "normalize_unit",
    "dashboard",
    "evidence_manifest",
    "deterministic_manifest",
    "compute_evaluation_metrics",
    "compute_graduated_rbf_payout",
]
