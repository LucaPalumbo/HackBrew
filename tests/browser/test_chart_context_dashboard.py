"""Check that smoothed curves only use real samples and their drawing context."""

from datetime import datetime

import httpx
import pytest
from playwright.sync_api import Locator, Page, expect

from tests.browser.navigation import open_raw_readings
from tests.payloads import fermentation_payload, gateway_lettura


def trace_bounds(canvas: Locator, color: list[int]) -> list[int]:
    dimensions: list[int] = canvas.evaluate(
        """(canvas, color) => {
          const {width, height} = canvas;
          const pixels = canvas.getContext('2d').getImageData(0, 0, width, height).data;
          let left = canvas.width, right = 0, top = canvas.height, bottom = 0;
          for (let y = 0; y < canvas.height; y++) for (let x = 0; x < canvas.width; x++) {
            const i = (y * canvas.width + x) * 4;
            const matches = color.every((value, n) => Math.abs(pixels[i+n] - value) < 14);
            if (pixels[i+3] > 140 && matches) {
              left = Math.min(left, x); right = Math.max(right, x);
              top = Math.min(top, y); bottom = Math.max(bottom, y);
            }
          }
          return [Math.max(0, right - left), Math.max(0, bottom - top)];
        }""",
        color,
    )
    return dimensions


@pytest.mark.parametrize("width", [1440, 390])
def test_curve_crosses_an_empty_window_without_inventing_readings(
    page: Page, api: httpx.Client, width: int
) -> None:
    cycle = api.post("/api/fermentations", json=fermentation_payload(api, "Zoom reale")).json()[
        "fermentation"
    ]
    base = datetime.fromisoformat(cycle["started_at"]).timestamp() + 28800
    for offset, temperature in ((0, 0), (14400, 40)):
        api.post(
            "/telemetry", json=gateway_lettura(timestamp=base + offset, temperature=temperature)
        ).raise_for_status()
    page.set_viewport_size({"width": width, "height": 1000})
    page.goto(f"{api.base_url}?fermentation={cycle['id']}")
    chart = page.get_by_role("region", name="Grafico delle misure")
    chart.get_by_role("button", name="Densità", exact=True).click()
    chart.get_by_role("button", name="1h", exact=True).click()
    interval = chart.get_by_role("slider", name="Periodo selezionato")
    interval.press("PageDown")
    canvas = chart.get_by_role("img", name="Grafico a linee: 0 letture", exact=True)
    expect(canvas).to_be_visible()
    full_width = canvas.evaluate("canvas => canvas.width")
    assert trace_bounds(canvas, [228, 146, 68])[0] > full_width * 0.5
    canvas.hover()
    expect(chart.get_by_role("status", name="Valori nel grafico")).to_have_count(0)
    dialog = open_raw_readings(page)
    expect(dialog.get_by_text("Nessuna lettura in questo intervallo.")).to_be_visible()
    page.keyboard.press("Escape")
    expect(page.get_by_role("button", name="Dati grezzi e CSV", exact=True)).to_be_focused()
    lower_bound = interval.get_attribute("aria-valuemin")
    assert lower_bound is not None
    interval.press("Home")
    expect(interval).to_have_attribute("aria-valuenow", lower_bound)
    expect(canvas).to_be_visible()
    assert trace_bounds(canvas, [228, 146, 68])[0] < full_width * 0.2


def test_optional_curves_skip_unavailable_values_but_keep_raw_measurements(
    page: Page, api: httpx.Client
) -> None:
    cycle = api.post(
        "/api/fermentations", json=fermentation_payload(api, "Contesto opzionale")
    ).json()["fermentation"]
    base = datetime.fromisoformat(cycle["started_at"]).timestamp() + 1
    for index in range(5):
        payload = gateway_lettura(
            timestamp=base + index * 3600,
            valid=index in (0, 4),
            gravity_velocity=index - 2 if index in (0, 4) else -999,
            accel_x=2 - index,
        )
        if index in (1, 2, 3):
            payload.pop("accel_x")
        api.post("/telemetry", json=payload).raise_for_status()
    page.goto(f"{api.base_url}?fermentation={cycle['id']}")
    chart = page.get_by_role("region", name="Grafico delle misure")
    for label in ("Velocità", "Accelerometro X", "Temperatura", "Densità"):
        chart.get_by_role("button", name=label, exact=True).click()
    chart.get_by_role("button", name="1h", exact=True).click()
    chart.get_by_role("slider", name="Periodo selezionato").press("PageDown")
    canvas = chart.get_by_role("img", name="Grafico a linee: 1 lettura", exact=True)
    expect(canvas).to_be_visible()
    full_width = canvas.evaluate("canvas => canvas.width")
    assert trace_bounds(canvas, [242, 122, 152])[0] > full_width * 0.5
    assert trace_bounds(canvas, [87, 159, 237])[0] > full_width * 0.5
    dialog = open_raw_readings(page)
    value = dialog.get_by_role("cell", name="-999", exact=True)
    expect(value).to_have_attribute("title", "Non valida")
