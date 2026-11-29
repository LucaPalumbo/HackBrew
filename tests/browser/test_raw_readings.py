"""The raw readings dialog uses the interval and measurements of the chart."""

import csv
from datetime import datetime

import httpx
import pytest
from playwright.sync_api import Page, Route, expect

from tests.payloads import fermentation_payload, gateway_lettura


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
    assert expected[1]["timestamp"] == expected[2]["timestamp"] == base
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
