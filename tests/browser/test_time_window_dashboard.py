import os
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path

import httpx
import pytest
from playwright.sync_api import Browser, Locator, Page, expect

from tests.browser.navigation import close_raw_readings, open_raw_readings
from tests.payloads import fermentation_payload, gateway_lettura


def value(handle: Locator) -> float:
    return float(handle.get_attribute("aria-valuenow") or "nan")


def overview(page: Page, count: int) -> Locator:
    unit = "lettura" if count == 1 else "letture"
    return page.locator(f'svg[aria-label="Anteprima densità: {count} {unit}"]')


@pytest.fixture
def page(browser: Browser, api: httpx.Client, width: int) -> Iterator[Page]:
    context = browser.new_context(
        locale="it-IT",
        has_touch=width == 390,
        is_mobile=width == 390,
        viewport={"width": width, "height": 1000},
    )
    yield context.new_page()
    context.close()


@pytest.mark.parametrize("width", [1440, 390])
def test_period_loads_all_pages_and_freezes_until_return_to_live(
    page: Page, api: httpx.Client, width: int
) -> None:
    cycle = api.post("/api/fermentations", json=fermentation_payload(api, "Periodo")).json()[
        "fermentation"
    ]
    base = datetime.fromisoformat(cycle["started_at"]).timestamp()
    for index in range(405):
        api.post(
            "/telemetry",
            json=gateway_lettura(
                timestamp=base + index * 60, specific_gravity=1.080 - index * 0.0001
            ),
        ).raise_for_status()
    page.goto(str(api.base_url) + "?fermentation=" + cycle["id"])
    # Loading all pages shares the application's ten-second request budget.
    expect(page.get_by_role("img", name="Grafico a linee: 405 letture", exact=True)).to_be_visible(
        timeout=15000
    )
    open_raw_readings(page)
    page.get_by_role("button", name="Successiva", exact=True).click()
    expect(page.get_by_text("405 letture · pagina 2 di 41")).to_be_visible()
    close_raw_readings(page)
    page.get_by_role("button", name="1h", exact=True).click()
    preview = overview(page, 405)
    expect(preview).to_be_visible()
    path = preview.locator(".p-overview-line").get_attribute("d")
    assert path and path.count("L") == 404
    if directory := os.environ.get("HACKBREW_SCREENSHOT_DIR"):
        navigator = page.get_by_role("region", name="Grafico delle misure")
        navigator.evaluate("element => element.scrollIntoView({block: 'center'})")
        navigator.screenshot(path=Path(directory) / f"navigatore-{width}.png")
    preview_box = preview.bounding_box()
    chart_box = page.get_by_role(
        "img", name="Grafico a linee: 61 letture", exact=True
    ).bounding_box()
    assert preview_box is not None and chart_box is not None
    assert preview_box["y"] < chart_box["y"]
    assert preview_box["width"] > chart_box["width"] * 0.85
    open_raw_readings(page)
    expect(page.get_by_role("button", name="Precedente", exact=True)).to_be_disabled()
    close_raw_readings(page)
    expect(page.get_by_role("button", name="Batteria", exact=True)).to_have_attribute(
        "aria-pressed", "false"
    )
    expect(page.get_by_role("img", name="Grafico a linee: 61 letture", exact=True)).to_be_visible()
    page.get_by_role("slider", name="Periodo selezionato").press("ArrowLeft")
    selected = page.get_by_label("Intervallo visualizzato").inner_text()
    api.post("/telemetry", json=gateway_lettura(timestamp=base + 405 * 60)).raise_for_status()
    page.wait_for_timeout(1500)
    expect(page.get_by_label("Intervallo visualizzato")).to_have_text(selected)
    expect(overview(page, 406)).to_be_visible()
    other = api.post("/api/pills", json={"name": "Altra", "mac": "11:22:33:44:55:66"}).json()[
        "pill"
    ]
    api.post(
        "/api/fermentations", json={"name": "Altro ciclo", "pill_id": other["id"]}
    ).raise_for_status()
    api.post(
        "/telemetry", json=gateway_lettura(pill_mac=other["mac"], timestamp=base + 90000)
    ).raise_for_status()
    page.wait_for_timeout(1200)
    expect(page.get_by_label("Intervallo visualizzato")).to_have_text(selected)
    expect(overview(page, 406)).to_be_visible()
    page.get_by_role("button", name="Torna al live", exact=True).click()
    expect(page.get_by_label("Intervallo visualizzato")).not_to_have_text(selected)
    page.route(
        "**/api/fermentations/*/readings?*", lambda route: route.fulfill(status=503, body="{}")
    )
    page.reload()
    expect(page.get_by_role("alert")).to_contain_text("Non è stato possibile")
    page.unroute("**/api/fermentations/*/readings?*")
    page.get_by_role("button", name="Riprova storico", exact=True).click()
    expect(page.get_by_role("alert")).to_have_count(0)


@pytest.mark.parametrize("width", [1440, 390])
def test_chart_gestures_and_keyboard_controls_expose_the_selected_interval(
    page: Page, api: httpx.Client, width: int
) -> None:
    page.set_viewport_size({"width": width, "height": 1000})
    cycle = api.post("/api/fermentations", json=fermentation_payload(api, "Gesti")).json()[
        "fermentation"
    ]
    base = datetime.fromisoformat(cycle["started_at"]).timestamp()
    for index in range(12):
        api.post(
            "/telemetry", json=gateway_lettura(timestamp=base + index * 3600)
        ).raise_for_status()
    page.goto(str(api.base_url) + "?fermentation=" + cycle["id"])
    interval = page.get_by_label("Intervallo visualizzato")
    expect(interval).to_be_visible()
    canvas = page.get_by_role("img", name="Grafico a linee:", exact=False)
    canvas.scroll_into_view_if_needed()
    box = canvas.bounding_box()
    assert box is not None
    x, y = box["x"] + box["width"] * 0.6, box["y"] + box["height"] * 0.5
    before = interval.inner_text()
    page.mouse.move(x, y)
    page.mouse.wheel(0, -200)
    expect(interval).not_to_have_text(before)
    before = interval.inner_text()
    page.mouse.move(x - 80, y)
    page.mouse.down()
    page.mouse.move(x + 30, y, steps=8)
    page.mouse.up()
    expect(interval).not_to_have_text(before)
    page.get_by_role("button", name="Sposta", exact=True).click()
    canvas.scroll_into_view_if_needed()
    box = canvas.bounding_box()
    assert box is not None
    x, y = box["x"] + box["width"] * 0.6, box["y"] + box["height"] * 0.5
    before = interval.inner_text()
    page.mouse.move(x, y)
    page.mouse.down()
    page.mouse.move(x + 50, y, steps=8)
    page.mouse.up()
    expect(interval).not_to_have_text(before)
    before = interval.inner_text()
    page.get_by_label("Inizio intervallo", exact=True).focus()
    page.keyboard.press("ArrowRight")
    expect(interval).not_to_have_text(before)
    page.get_by_role("button", name="Tutto", exact=True).click()
    expect(page.get_by_role("img", name="Grafico a linee: 12 letture", exact=True)).to_be_visible()
    canvas.scroll_into_view_if_needed()
    box = canvas.bounding_box()
    assert box is not None
    x, y = box["x"] + box["width"] * 0.5, box["y"] + box["height"] * 0.5
    session = page.context.new_cdp_session(page)
    before = interval.inner_text()
    session.send(
        "Input.dispatchTouchEvent",
        {
            "type": "touchStart",
            "touchPoints": [{"x": x - 30, "y": y, "id": 1}, {"x": x + 30, "y": y, "id": 2}],
        },
    )
    session.send(
        "Input.dispatchTouchEvent",
        {
            "type": "touchMove",
            "touchPoints": [{"x": x - 70, "y": y, "id": 1}, {"x": x + 70, "y": y, "id": 2}],
        },
    )
    session.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    expect(interval).not_to_have_text(before)
    before = interval.inner_text()
    session.send(
        "Input.dispatchTouchEvent",
        {"type": "touchStart", "touchPoints": [{"x": x, "y": y, "id": 3}]},
    )
    session.send(
        "Input.dispatchTouchEvent",
        {"type": "touchMove", "touchPoints": [{"x": x + 40, "y": y, "id": 3}]},
    )
    session.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    expect(interval).not_to_have_text(before)
    session.detach()


@pytest.mark.parametrize("width", [1440, 390])
def test_overview_window_moves_without_changing_duration_and_clamps_to_bounds(
    page: Page, api: httpx.Client, width: int
) -> None:
    cycle = api.post(
        "/api/fermentations", json=fermentation_payload(api, "Finestra mobile")
    ).json()["fermentation"]
    base = datetime.fromisoformat(cycle["started_at"]).timestamp()
    for index in range(12):
        api.post(
            "/telemetry", json=gateway_lettura(timestamp=base + index * 3600)
        ).raise_for_status()
    page.goto(f"{api.base_url}?fermentation={cycle['id']}")
    page.get_by_role("button", name="1h", exact=True).click()
    selection = page.get_by_role("slider", name="Periodo selezionato", exact=True)
    expect(selection).to_be_visible()
    start = page.get_by_label("Inizio intervallo", exact=True)
    end = page.get_by_label("Fine intervallo", exact=True)
    minimum = float(start.get_attribute("aria-valuemin") or "nan")
    assert value(end) - value(start) == pytest.approx(3600)
    selection.evaluate("element => element.scrollIntoView({block: 'center'})")
    box = selection.bounding_box()
    assert box is not None
    x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    assert selection.evaluate(
        "(element, [x, y]) => element.contains(document.elementFromPoint(x, y))", [x, y]
    )
    page.mouse.move(x, y)
    page.mouse.down()
    page.mouse.move(box["x"] - 50, y, steps=8)
    page.mouse.up()
    expect(start).not_to_have_attribute("aria-valuenow", str(base + 36000))
    assert value(start) < base + 36000
    assert value(end) - value(start) == pytest.approx(3600)
    selection.focus()
    selection.press("Home")
    assert value(start) == minimum
    selection.press("ArrowLeft")
    assert value(start) == minimum
    selection.press("End")
    assert value(end) == pytest.approx(base + 39600, rel=0, abs=0.00001)
    assert value(end) - value(start) == pytest.approx(3600)
    expect(page.get_by_text("Esplorazione", exact=True)).to_be_visible()
    expect(page.get_by_text("Caricamento storico…", exact=True)).to_have_count(0)
    selection.evaluate("element => element.scrollIntoView({block: 'center'})")
    box = selection.bounding_box()
    assert box is not None
    selected_before_touch = page.get_by_label("Intervallo visualizzato").inner_text()
    x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
    assert selection.evaluate(
        "(element, [x, y]) => element.contains(document.elementFromPoint(x, y))", [x, y]
    )
    session = page.context.new_cdp_session(page)
    session.send(
        "Input.dispatchTouchEvent",
        {"type": "touchStart", "touchPoints": [{"x": x, "y": y, "id": 1}]},
    )
    session.send(
        "Input.dispatchTouchEvent",
        {"type": "touchMove", "touchPoints": [{"x": x - 40, "y": y, "id": 1}]},
    )
    session.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    session.detach()
    expect(page.get_by_label("Intervallo visualizzato")).not_to_have_text(selected_before_touch)
    assert value(end) < base + 39600
    assert value(end) - value(start) == pytest.approx(3600)
    # Both real thumbs share the preview. Move the start thumb with the mouse,
    # independently of the center region and keyboard alternatives.
    page.get_by_role("button", name="Tutto", exact=True).click()
    expect(page.get_by_role("img", name="Grafico a linee: 12 letture", exact=True)).to_be_visible()
    start.scroll_into_view_if_needed()
    box = start.bounding_box()
    assert box is not None
    page.mouse.move(box["x"] + 12, box["y"] + box["height"] / 2)
    page.mouse.down()
    page.mouse.move(box["x"] + 75, box["y"] + box["height"] / 2, steps=8)
    page.mouse.up()
    assert value(start) > minimum + 1000
    assert value(end) == pytest.approx(base + 39600, rel=0, abs=0.00001)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")


@pytest.mark.parametrize("width", [1440, 390])
def test_empty_and_single_reading_keep_tiny_windows_accessible(
    page: Page, api: httpx.Client, width: int
) -> None:
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    cycle = api.post("/api/fermentations", json=fermentation_payload(api, "Prima lettura")).json()[
        "fermentation"
    ]
    page.goto(f"{api.base_url}?fermentation={cycle['id']}")
    expect(
        page.get_by_text("In attesa della prima lettura della fermentazione", exact=True)
    ).to_be_visible()
    expect(page.get_by_role("slider", name="Fine intervallo")).to_have_count(0)
    base = datetime.fromisoformat(cycle["started_at"]).timestamp()
    api.post("/telemetry", json=gateway_lettura(timestamp=base + 1)).raise_for_status()
    expect(overview(page, 1)).to_be_visible()
    start = page.get_by_label("Inizio intervallo", exact=True)
    end = page.get_by_label("Fine intervallo", exact=True)
    start.focus()
    start.press("End")
    assert 0 < value(end) - value(start) <= 1.01
    start.press("ArrowRight")
    end.focus()
    end.press("Home")
    assert value(start) < value(end)
    window = page.get_by_role("slider", name="Periodo selezionato", exact=True)
    window.focus()
    window.press("Home")
    window.press("End")
    assert value(start) < value(end)
    page.get_by_role("button", name="1h", exact=True).click()
    expect(page.get_by_text("Caricamento storico…", exact=True)).to_have_count(0)
    assert value(start) < value(end)
    assert errors == []


@pytest.mark.parametrize("width", [1440, 390])
def test_presets_apply_without_reloading_history_and_keep_the_series(
    page: Page, api: httpx.Client, width: int
) -> None:
    cycle = api.post(
        "/api/fermentations", json=fermentation_payload(api, "Risposte invertite")
    ).json()["fermentation"]
    base = datetime.fromisoformat(cycle["started_at"]).timestamp()
    for index in range(12):
        api.post(
            "/telemetry", json=gateway_lettura(timestamp=base + index * 3600)
        ).raise_for_status()
    page.goto(f"{api.base_url}?fermentation={cycle['id']}")
    expect(page.get_by_role("img", name="Grafico a linee: 12 letture", exact=True)).to_be_visible()
    battery = page.get_by_role("button", name="Batteria", exact=True)
    battery.click()
    requests: list[str] = []
    page.on(
        "request",
        lambda request: (
            requests.append(request.url)
            if "/readings?" in request.url or "/chart-context?" in request.url
            else None
        ),
    )
    page.get_by_role("button", name="6h", exact=True).click()
    page.get_by_role("button", name="1h", exact=True).click()
    expect(page.get_by_role("img", name="Grafico a linee: 2 letture", exact=True)).to_be_visible()
    expect(battery).to_have_attribute("aria-pressed", "true")
    expect(overview(page, 12)).to_be_visible()
    assert requests == []


@pytest.mark.parametrize("width", [1440, 390])
def test_nearby_handles_can_both_be_grabbed_with_mouse_and_touch(
    page: Page, api: httpx.Client, width: int
) -> None:
    cycle = api.post(
        "/api/fermentations", json=fermentation_payload(api, "Maniglie vicine")
    ).json()["fermentation"]
    base = datetime.fromisoformat(cycle["started_at"]).timestamp()
    for offset in (0, 39600):
        api.post("/telemetry", json=gateway_lettura(timestamp=base + offset)).raise_for_status()
    page.goto(f"{api.base_url}?fermentation={cycle['id']}")
    start = page.get_by_label("Inizio intervallo", exact=True)
    end = page.get_by_label("Fine intervallo", exact=True)
    start.focus()
    start.press("End")
    initial_start = value(start)
    start.scroll_into_view_if_needed()
    box = start.bounding_box()
    assert box is not None
    # Both handles are near the right edge at the minimum zoom duration.
    x, y = box["x"] + box["width"] - 12, box["y"] + 12
    page.mouse.move(x, y)
    page.mouse.down()
    page.mouse.move(x - 30, y, steps=6)
    page.mouse.up()
    assert value(start) < initial_start - 1000
    expect(page.get_by_text("Caricamento storico…", exact=True)).to_have_count(0)
    previous_start = value(start)
    previous_end = value(end)
    selected_before_touch = page.get_by_label("Intervallo visualizzato").inner_text()
    box = end.bounding_box()
    assert box is not None
    x, y = box["x"] + box["width"] - 12, box["y"] + box["height"] / 2
    session = page.context.new_cdp_session(page)
    session.send(
        "Input.dispatchTouchEvent",
        {"type": "touchStart", "touchPoints": [{"x": x, "y": y, "id": 1}]},
    )
    session.send(
        "Input.dispatchTouchEvent",
        {"type": "touchMove", "touchPoints": [{"x": x - 20, "y": y, "id": 1}]},
    )
    session.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    session.detach()
    expect(page.get_by_label("Intervallo visualizzato")).not_to_have_text(selected_before_touch)
    assert value(start) == pytest.approx(previous_start, rel=0, abs=0.00001)
    assert previous_start < value(end) < previous_end - 100
