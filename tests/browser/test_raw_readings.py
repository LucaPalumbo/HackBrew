"""The raw readings dialog uses the interval and measurements of the chart."""

import csv
from datetime import datetime
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
from playwright.sync_api import Page, Route, expect

from tests.payloads import fermentation_payload, gateway_lettura


def assert_rows_match(rows: list[dict[str, str]], expected: list[dict[str, object]]) -> None:
    assert len(rows) == len(expected)
    for row, reading in zip(rows, expected, strict=True):
        assert row.keys() == reading.keys()
        for key, value in reading.items():
            if isinstance(value, bool):
                assert row[key] == str(value).lower()
            elif isinstance(value, (int, float)):
                assert float(row[key]) == value
            else:
                assert row[key] == (value if value is not None else "")


@pytest.mark.parametrize("width", [1440, 390])
def test_raw_readings_paginate_the_scope_and_restore_the_chart(
    page: Page, api: httpx.Client, width: int
) -> None:
    cycle = api.post(
        "/api/fermentations", json=fermentation_payload(api, "Dati su richiesta")
    ).json()["fermentation"]
    base = datetime.fromisoformat(cycle["started_at"]).timestamp() + 1
    for index in range(25):
        api.post(
            "/telemetry",
            json=gateway_lettura(
                timestamp=base + index * 600,
                specific_gravity=1060 if index == 0 else 1049.125,
                valid=index == 0,
            ),
        ).raise_for_status()
    page.set_viewport_size({"width": width, "height": 1000})
    page.goto(f"{api.base_url}?fermentation={cycle['id']}")
    chart = page.get_by_role("region", name="Grafico delle misure")
    battery = chart.get_by_role("button", name="Batteria", exact=True)
    battery.click()
    chart.get_by_role("button", name="1h", exact=True).click()
    interval = chart.get_by_label("Intervallo visualizzato").inner_text()
    dialog = page.get_by_role("dialog", name="Dati grezzi", exact=True)
    expect(dialog).to_have_count(0)
    opener = chart.get_by_role("button", name="Dati grezzi e CSV del grafico", exact=True)
    opener.click()
    table = dialog.get_by_role("table", name="Letture della fermentazione")
    period = dialog.get_by_role("combobox", name="Periodo")
    expect(period).to_have_value("window")
    expect(table.get_by_role("columnheader")).to_have_count(8)
    expect(table.get_by_role("row")).to_have_count(8)
    if width == 390:
        with page.expect_download() as download:
            dialog.get_by_role("button", name="Scarica CSV", exact=True).click()
        with download.value.path().open(newline="", encoding="utf-8") as stream:
            rows = list(csv.DictReader(stream))
        assert [float(row["timestamp"]) for row in rows] == [
            base + index * 600 for index in range(18, 25)
        ]

    period.select_option("all")
    expect(table.get_by_role("row")).to_have_count(11)
    previous = dialog.get_by_role("button", name="Precedente", exact=True)
    next_page = dialog.get_by_role("button", name="Successiva", exact=True)
    expect(previous).to_be_disabled()
    next_page.click()
    expect(dialog.get_by_text("25 letture · pagina 2 di 3")).to_be_visible()
    next_page.click()
    expect(table.get_by_role("row")).to_have_count(6)
    expect(next_page).to_be_disabled()
    previous.click()
    expect(dialog.get_by_text("25 letture · pagina 2 di 3")).to_be_visible()

    if width == 1440:
        with page.expect_download() as download:
            dialog.get_by_role("button", name="Scarica CSV", exact=True).click()
        with download.value.path().open(newline="", encoding="utf-8") as stream:
            rows = list(csv.DictReader(stream))
        assert len(rows) == 25
        assert float(rows[0]["timestamp"]) == base
        assert float(rows[0]["specific_gravity"]) == 1.06
        assert rows[0]["valid"] == "true"
        assert rows[0]["pill_id"] == cycle["pill_id"]

    box = dialog.bounding_box()
    assert box
    if width == 390:
        assert box["x"] == 0 and box["y"] == 0
        assert box["width"] == 390 and box["height"] == 1000
    dialog.get_by_role("button", name="Chiudi dati grezzi").focus()
    page.keyboard.press("Shift+Tab")
    assert dialog.evaluate("element => element.contains(document.activeElement)")
    page.keyboard.press("Escape")
    expect(dialog).to_have_count(0)
    expect(opener).to_be_focused()
    expect(battery).to_have_attribute("aria-pressed", "true")
    expect(chart.get_by_label("Intervallo visualizzato")).to_have_text(interval)


def test_csv_retries_after_a_failed_page_and_preserves_the_full_sample_data(
    page: Page, api: httpx.Client
) -> None:
    cycle = api.post("/api/fermentations", json=fermentation_payload(api, "CSV completo")).json()[
        "fermentation"
    ]
    base = datetime.fromisoformat(cycle["started_at"]).timestamp() + 1.123456
    for index in range(202):
        data = gateway_lettura(
            timestamp=base + max(index - 2, 0) * 30,
            specific_gravity=1049.125 + index / 4096,
        )
        if index == 1:
            del data["accel_y"]
        api.post("/telemetry", json=data).raise_for_status()
    readings_url = f"/api/fermentations/{cycle['id']}/readings"
    newest = api.get(readings_url).json()
    older = api.get(readings_url, params={"before": newest["next_before"]}).json()
    expected = older["readings"] + newest["readings"]
    assert len(expected) == 202
    assert older["readings"][-1]["timestamp"] == base
    assert newest["readings"][0]["timestamp"] == base
    assert older["readings"][-1]["specific_gravity"] != newest["readings"][0]["specific_gravity"]
    page.goto(f"{api.base_url}?fermentation={cycle['id']}")
    page.get_by_role("button", name="Dati grezzi e CSV del grafico").click()
    dialog = page.get_by_role("dialog", name="Dati grezzi")
    dialog.get_by_role("combobox", name="Periodo").select_option("all")
    save = dialog.get_by_role("button", name="Scarica CSV", exact=True)
    pattern = f"**{readings_url}?*before=*"

    def fail_page(route: Route) -> None:
        route.fulfill(status=503, json={})

    page.route(pattern, fail_page)
    downloads: list[str] = []
    page.on("download", lambda download: downloads.append(download.suggested_filename))
    save.click()
    expect(dialog.get_by_role("alert")).to_have_text("Impossibile scaricare il CSV. Riprova.")
    assert not downloads
    page.unroute(pattern)
    with page.expect_download() as download:
        save.click()
    with download.value.path().open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    assert_rows_match(rows, expected)


def test_csv_full_scope_uses_a_cutoff_fixed_when_the_export_starts(
    page: Page, api: httpx.Client
) -> None:
    cycle = api.post(
        "/api/fermentations", json=fermentation_payload(api, "Scadenza export")
    ).json()["fermentation"]
    other = api.post(
        "/api/pills", json={"name": "Pillola esclusa", "mac": "11:22:33:44:55:66"}
    ).json()["pill"]
    api.post(
        "/api/fermentations", json={"name": "Ciclo escluso", "pill_id": other["id"]}
    ).raise_for_status()
    base = datetime.fromisoformat(cycle["started_at"]).timestamp() + 1.123456
    for index in range(201):
        api.post(
            "/telemetry",
            json=gateway_lettura(
                timestamp=base + index * 30,
                specific_gravity=1049.125 + index / 4096,
            ),
        ).raise_for_status()
    for index in (0, 100, 200):
        api.post(
            "/telemetry",
            json=gateway_lettura(
                pill_mac=other["mac"],
                timestamp=base + index * 30,
                specific_gravity=1110.5,
                accel_x=9.5,
            ),
        ).raise_for_status()
    page.goto(f"{api.base_url}?fermentation={cycle['id']}")
    page.get_by_role("button", name="Dati grezzi e CSV", exact=True).click()
    dialog = page.get_by_role("dialog", name="Dati grezzi", exact=True)
    dialog.get_by_role("combobox", name="Periodo").select_option("all")

    before_click = base + 201 * 30
    api.post(
        "/telemetry",
        json=gateway_lettura(
            timestamp=before_click,
            specific_gravity=1075.5,
            accel_x=-1.25,
        ),
    ).raise_for_status()
    detail = api.get(f"/api/fermentations/{cycle['id']}").json()
    assert detail["latest_reading"]["timestamp"] == before_click

    live = before_click + 30
    injected: list[bool] = []
    readings_url = f"/api/fermentations/{cycle['id']}/readings"
    pattern = f"**{readings_url}?*before=*"

    def inject_reading(route: Route) -> None:
        if not injected:
            api.post(
                "/telemetry",
                json=gateway_lettura(timestamp=live, specific_gravity=1088.25),
            ).raise_for_status()
            injected.append(True)
        route.continue_()

    page.route(pattern, inject_reading)
    save = dialog.get_by_role("button", name="Scarica CSV", exact=True)
    with page.expect_download() as download:
        save.click()
    page.unroute(pattern)
    assert injected

    with download.value.path().open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    timestamps = [float(row["timestamp"]) for row in rows]
    assert timestamps == [base + index * 30 for index in range(202)]
    assert live not in timestamps
    assert {row["pill_id"] for row in rows} == {cycle["pill_id"]}
    assert {row["pill_mac"] for row in rows} == {"AA:BB:CC:DD:EE:FF"}
    assert float(rows[-1]["specific_gravity"]) == 1.0755
    assert float(rows[-1]["accel_x"]) == -1.25
    assert all(float(row["specific_gravity"]) != 1.1105 for row in rows)


def test_csv_window_keeps_the_bounds_captured_when_the_dialog_opened(
    page: Page, api: httpx.Client
) -> None:
    cycle = api.post(
        "/api/fermentations", json=fermentation_payload(api, "Finestra esportata")
    ).json()["fermentation"]
    base = datetime.fromisoformat(cycle["started_at"]).timestamp() + 1.123456
    for index in range(25):
        api.post(
            "/telemetry",
            json=gateway_lettura(
                timestamp=base + index * 600,
                specific_gravity=1049.125 + index / 4096,
            ),
        ).raise_for_status()
    page.goto(f"{api.base_url}?fermentation={cycle['id']}")
    chart = page.get_by_role("region", name="Grafico delle misure")
    chart.get_by_role("button", name="1h", exact=True).click()
    chart.get_by_role("button", name="Dati grezzi e CSV del grafico", exact=True).click()
    dialog = page.get_by_role("dialog", name="Dati grezzi", exact=True)
    period = dialog.get_by_role("combobox", name="Periodo")
    expect(period).to_have_value("window")

    inside = base + 20 * 600 + 0.125
    before_window = base + 17 * 600
    outside_late = base + 25 * 600
    for timestamp, gravity in (
        (inside, 1062.25),
        (before_window, 1071.5),
        (outside_late, 1082.75),
    ):
        api.post(
            "/telemetry",
            json=gateway_lettura(timestamp=timestamp, specific_gravity=gravity),
        ).raise_for_status()

    save = dialog.get_by_role("button", name="Scarica CSV", exact=True)
    with (
        page.expect_request(
            lambda request: "/readings?" in request.url and "from_timestamp=" in request.url
        ) as request_info,
        page.expect_download() as download,
    ):
        save.click()

    query = parse_qs(urlsplit(request_info.value.url).query)
    from_timestamp = float(query["from_timestamp"][0])
    to_timestamp = float(query["to_timestamp"][0])
    assert to_timestamp == base + 24 * 600
    assert from_timestamp == pytest.approx(to_timestamp - 3600)

    readings_url = f"/api/fermentations/{cycle['id']}/readings"
    expected = api.get(
        readings_url,
        params={
            "from_timestamp": from_timestamp,
            "to_timestamp": to_timestamp,
            "limit": 200,
        },
    ).json()["readings"]
    with download.value.path().open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    assert_rows_match(rows, expected)
    timestamps = [float(row["timestamp"]) for row in rows]
    assert inside in timestamps
    assert before_window not in timestamps
    assert outside_late not in timestamps
    assert all(timestamp <= to_timestamp for timestamp in timestamps)
