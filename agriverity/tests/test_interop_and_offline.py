"""GS1 EPCIS 2.0, OGC SensorThings 2.0, Offline Sync Conflict Resolution & Grounded AI tests."""
from __future__ import annotations


def test_gs1_epcis2_export_and_import_roundtrip(client):
    lot = client.post(
        "/api/lots",
        json={"code": "LOT-EPCIS-001", "commodity": "Irish Potatoes", "quantity": 1000, "unit": "kg", "origin": "Nyandarua"},
    ).json()
    lid = lot["id"]
    client.post(
        f"/api/lots/{lid}/events",
        json={"event_type": "shipment_dispatched", "location": "Ol Kalou", "quantity": 1000, "sensor_snapshot": {"temp_c": 14.2}},
    )
    epcis = client.get(f"/api/lots/{lid}/epcis")
    assert epcis.status_code == 200
    doc = epcis.json()
    assert doc["type"] == "EPCISDocument"
    assert doc["schemaVersion"] == "2.0"
    assert len(doc["epcisBody"]["eventList"]) == 2

    # Import into another lot
    lot2 = client.post(
        "/api/lots",
        json={"code": "LOT-EPCIS-002", "commodity": "Irish Potatoes", "quantity": 1000, "unit": "kg"},
    ).json()
    imp = client.post(f"/api/lots/{lot2['id']}/epcis", json={"epcis_document": doc})
    assert imp.status_code == 200
    assert imp.json()["imported_events"] == 2


def test_ogc_sensorthings_and_anomaly_flagging(client):
    dev = client.post(
        "/api/sensors",
        json={
            "device_uid": "IOT-TEST-MOIST-99",
            "name": "Test Grain Moisture Probe",
            "observed_property": "moisture_content",
            "unit": "%",
            "min_valid_value": 5.0,
            "max_valid_value": 25.0,
        },
    )
    assert dev.status_code == 200

    ok_obs = client.post(
        "/api/sensorthings/v2.0/Observations",
        json={"device_uid": "IOT-TEST-MOIST-99", "result": 12.5},
    )
    assert ok_obs.status_code == 200
    assert ok_obs.json()["quality_status"] == "valid"

    bad_obs = client.post(
        "/api/sensorthings/v2.0/Observations",
        json={"device_uid": "IOT-TEST-MOIST-99", "result": 88.0},
    )
    assert bad_obs.status_code == 200
    assert bad_obs.json()["quality_status"] == "flagged_anomaly"

    feed = client.get("/api/sensorthings/v2.0")
    assert feed.status_code == 200
    assert feed.json()["@iot.standard"] == "OGC SensorThings API 2.0"


def test_offline_batch_sync_idempotency_and_conflict_resolution(client):
    op = {
        "client_uuid": "offline-obs-uuid-777",
        "entity_type": "observation",
        "payload": {"subject": "Bag 7", "property": "moisture_content", "value": 13.0, "unit": "%"},
    }
    r1 = client.post("/api/sync/batch", json={"device_id": "phone-1", "operations": [op]})
    assert r1.status_code == 200
    assert r1.json()["applied_count"] == 1

    # Exact duplicate is idempotently recognized
    r2 = client.post("/api/sync/batch", json={"device_id": "phone-1", "operations": [op]})
    assert r2.json()["duplicate_count"] == 1
    assert r2.json()["conflict_count"] == 0

    # Conflicting measurement value for same client_uuid creates explicit conflict (not blind overwrite!)
    conflict_op = {
        "client_uuid": "offline-obs-uuid-777",
        "entity_type": "observation",
        "payload": {"subject": "Bag 7", "property": "moisture_content", "value": 16.4, "unit": "%"},
    }
    r3 = client.post("/api/sync/batch", json={"device_id": "phone-2", "operations": [conflict_op]})
    assert r3.json()["conflict_count"] == 1
    cid = r3.json()["conflicts"][0]["conflict_id"]

    res = client.post(
        f"/api/sync/conflicts/{cid}/resolve",
        json={"resolution": "merged_both", "notes": "Both readings preserved from two moisture probes."},
    )
    assert res.status_code == 200
    assert res.json()["resolution_status"] == "merged_both"


def test_ai_grounded_retrieval_and_zero_hallucination(client):
    res_hit = client.post(
        "/api/ai/query",
        json={"question": "How effective is hermetic storage for maize?", "commodity": "Maize"},
    )
    assert res_hit.status_code == 200
    assert res_hit.json()["status"] == "grounded_response"
    assert len(res_hit.json()["citations"]) >= 1

    res_miss = client.post(
        "/api/ai/query",
        json={"question": "quantum hydroponic moon bananas", "commodity": "MoonBananaXYZ"},
    )
    assert res_miss.status_code == 200
    assert res_miss.json()["status"] == "insufficient_evidence"

    an = client.get("/api/ai/anomalies")
    assert an.status_code == 200
    assert an.json()["total_anomalies"] >= 1
