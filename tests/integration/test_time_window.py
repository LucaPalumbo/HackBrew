from datetime import datetime

import httpx
import pytest

from tests.payloads import fermentation_payload, gateway_lettura


def test_explicit_interval_filters_pages_without_losing_equal_timestamps(api: httpx.Client) -> None:
    cycle = api.post("/api/fermentations", json=fermentation_payload(api, "Intervallo")).json()[
        "fermentation"
    ]
    start = datetime.fromisoformat(cycle["started_at"]).timestamp()
    for offset in (1, 2, 3):
        api.post("/telemetry", json=gateway_lettura(timestamp=start + offset)).raise_for_status()
    path = f"/api/fermentations/{cycle['id']}/readings"
    response = api.get(path, params={"from_timestamp": start + 2, "to_timestamp": start + 3})
    assert [r["timestamp"] for r in response.json()["readings"]] == [start + 2, start + 3]
    api.post(
        "/telemetry", json=gateway_lettura(timestamp=start + 2, specific_gravity=1040.123456)
    ).raise_for_status()
    found = []
    cursor = None
    while True:
        query = {"from_timestamp": str(start + 2), "to_timestamp": str(start + 3), "limit": "1"}
        if cursor:
            query["before"] = cursor
        page = api.get(path, params=query).json()
        found.extend(page["readings"])
        cursor = page["next_before"]
        if cursor is None:
            break
    assert len(found) == 3
    assert sorted(r["specific_gravity"] for r in found) == pytest.approx(
        [1.040123456, 1.050125, 1.050125], rel=0, abs=1e-12
    )
    bounded = []
    cursor = None
    while True:
        query = {"from_timestamp": str(start + 2), "to_timestamp": str(start + 2), "limit": "1"}
        if cursor:
            query["before"] = cursor
        page = api.get(path, params=query).json()
        bounded.extend(page["readings"])
        cursor = page["next_before"]
        if cursor is None:
            break
    assert len(bounded) == 2
    assert all(r["timestamp"] == start + 2 for r in bounded)
    for params in (
        {"from_timestamp": start + 4, "to_timestamp": start},
        {"from_timestamp": "nan"},
        {"to_timestamp": -1},
    ):
        assert api.get(path, params=params).status_code == 422


def test_latest_acquisition_bounds_a_complete_export_with_equal_timestamps(
    api: httpx.Client,
) -> None:
    cycle = api.post("/api/fermentations", json=fermentation_payload(api, "Cutoff")).json()[
        "fermentation"
    ]
    start = datetime.fromisoformat(cycle["started_at"]).timestamp()
    timestamp = start + 0.1234567
    for gravity in (1030.125, 1040.25, 1050.375, 1060.5):
        api.post(
            "/telemetry",
            json=gateway_lettura(timestamp=timestamp, specific_gravity=gravity),
        ).raise_for_status()
    detail = api.get(f"/api/fermentations/{cycle['id']}").json()
    cutoff = detail["latest_reading"]["timestamp"]
    assert cutoff == timestamp
    path = f"/api/fermentations/{cycle['id']}/readings"
    found = []
    cursor = None
    while True:
        query = {"to_timestamp": str(cutoff), "limit": "1"}
        if cursor:
            query["before"] = cursor
        page = api.get(path, params=query).json()
        found.extend(page["readings"])
        cursor = page["next_before"]
        if cursor is None:
            break
    assert len(found) == 4
    assert all(reading["timestamp"] == timestamp for reading in found)
    assert sorted(reading["specific_gravity"] for reading in found) == [
        1.030125,
        1.04025,
        1.050375,
        1.0605,
    ]
