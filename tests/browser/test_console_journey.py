"""One console journey joins registry, real bridge, regulation, archive and export."""

import os
from pathlib import Path
from typing import Any

import httpx
import pytest
from playwright.sync_api import Page, expect

from tests.assembled_system import COLD_ADVERTISEMENT
from tests.bridge_process import BridgeProcess, advertisement_fixture
from tests.browser.navigation import (
    close_raw_readings,
    finish_fermentation,
    open_raw_readings,
    show_management,
)
from tests.csv_export import assert_csv_matches
from tests.heating import wait_regulation
from tests.thermal import thermal_simulator


@pytest.fixture
def api(empty_api: httpx.Client) -> httpx.Client:
    return empty_api


def register_pill(page: Page, name: str, mac: str) -> dict[str, Any]:
    page.get_by_role("button", name="Aggiungi pillola", exact=True).click()
    page.get_by_label("Nome della pillola", exact=True).fill(name)
    page.get_by_label("MAC Bluetooth", exact=True).fill(mac)
    with page.expect_response(
        lambda response: response.request.method == "POST" and response.url.endswith("/api/pills")
    ) as response:
        page.get_by_role("button", name="Registra pillola", exact=True).click()
    assert response.value.status == 201
    pill: dict[str, Any] = response.value.json()["pill"]
    return pill


def create_cycle(
    page: Page, name: str, pill_id: str, heater_id: str | None = None
) -> dict[str, Any]:
    page.get_by_role("link", name="Nuova fermentazione", exact=True).first.click()
    page.get_by_label("Nome della fermentazione", exact=True).fill(name)
    page.get_by_label("Pillola della fermentazione", exact=True).select_option(pill_id)
    page.get_by_role("button", name="Continua", exact=True).click()
    if heater_id:
        page.get_by_label("Modalità della fermentazione", exact=True).select_option("heating")
        page.get_by_label("Dispositivo di riscaldamento", exact=True).select_option(heater_id)
        page.get_by_label("Temperatura minima (°C)", exact=True).fill("20")
        page.get_by_label("Temperatura massima (°C)", exact=True).fill("24")
        page.get_by_label("Isteresi (°C)", exact=True).fill("1")
    page.get_by_role("button", name="Continua", exact=True).click()
    with page.expect_response(
        lambda response: (
            response.request.method == "POST" and response.url.endswith("/api/fermentations")
        )
    ) as response:
        page.get_by_role("button", name="Avvia fermentazione", exact=True).click()
    assert response.value.status == 201
    cycle: dict[str, Any] = response.value.json()["fermentation"]
    expect(page.get_by_role("heading", name=name, level=1, exact=True)).to_be_visible()
    return cycle


@pytest.mark.parametrize("width", [1440, 390])
def test_console_journey_preserves_archive_and_csv_after_registry_changes(
    page: Page, empty_api: httpx.Client, tmp_path: Path, width: int
) -> None:
    api = empty_api
    page.set_viewport_size({"width": width, "height": 1000})
    navigation = page.get_by_role("navigation", name="Navigazione principale")
    with thermal_simulator("heating") as simulator:
        page.goto(f"{api.base_url}?page=devices")
        pill = register_pill(page, "Pillola accettazione", "AA:BB:CC:DD:EE:FF")
        monitor_pill = register_pill(page, "Pillola parallela", "11:22:33:44:55:66")
        page.get_by_role("tab", name="Dispositivi termici", exact=True).click()
        page.get_by_role("button", name="Aggiungi dispositivo termico", exact=True).click()
        page.get_by_label("Nome del dispositivo termico", exact=True).fill("Fascia accettazione")
        page.get_by_label("Funzioni del dispositivo", exact=True).select_option("heating")
        page.get_by_label("Indirizzo HTTP", exact=True).fill(str(simulator.base_url))
        page.get_by_role("button", name="Registra dispositivo termico", exact=True).click()
        device_card = page.get_by_role(
            "region", name="Dispositivo termico Fascia accettazione", exact=True
        )
        device_card.get_by_role("button", name="Verifica collegamento", exact=True).click()
        expect(device_card).to_contain_text("Spento confermato")
        device = api.get("/api/thermal-devices").json()["devices"][0]
        cycle = create_cycle(page, "IPA accettazione", pill["id"], device["id"])
        expect(page.get_by_role("button", name="Simula nuova lettura", exact=True)).to_have_count(0)
        expect(page.get_by_text("Confronta le proposte", exact=True)).to_have_count(0)
        monitor = create_cycle(page, "Monitor parallelo", monitor_pill["id"])
        bridge = BridgeProcess(
            tmp_path, str(api.base_url).rstrip("/"), interval=0.5, timeout_seconds=5
        )
        try:
            bridge.wait_message("pills=2")
            for mac, fixture in (
                (pill["mac"], advertisement_fixture("valid")),
                (pill["mac"], COLD_ADVERTISEMENT),
                (monitor_pill["mac"], advertisement_fixture("signed_accelerations")),
            ):
                bridge.advertise(mac, fixture)
                bridge.wait_message(f"reading_forwarded source={mac}")
            wait_regulation(api, cycle, "heating")
            navigation.get_by_role("link", name="Home", exact=True).click()
            expect(
                page.get_by_role("button", name="Apri Monitor parallelo", exact=False)
            ).to_be_visible()
            page.get_by_role("button", name="Apri IPA accettazione", exact=False).click()
            end = page.get_by_role(
                "slider", name="Fine intervallo", exact=True, include_hidden=True
            )
            end.press("ArrowRight")
            expect(page.get_by_role("button", name="Torna al live", exact=True)).to_be_visible()
            frozen_end = end.get_attribute("aria-valuenow")
            battery = page.get_by_role("button", name="Batteria", exact=True)
            battery.click()
            page.context.set_offline(True)
            expect(page.get_by_label("Collegamento live")).to_contain_text(
                "Riconnessione automatica"
            )
            bridge.advertise(monitor_pill["mac"], advertisement_fixture("valid"))
            bridge.wait_message(f"reading_forwarded source={monitor_pill['mac']}")
            bridge.advertise(pill["mac"], advertisement_fixture("valid"))
            bridge.wait_message(f"reading_forwarded source={pill['mac']}")
            page.context.set_offline(False)
            expect(page.get_by_label("Collegamento live")).to_have_text("Collegamento live attivo")
            assert frozen_end is not None
            expect(end).to_have_attribute("aria-valuenow", frozen_end)
            expect(battery).to_have_attribute("aria-pressed", "true")
            show_management(page)
            page.get_by_label("Nuova temperatura minima (°C)").fill("21")
            page.get_by_label("Nuova temperatura massima (°C)").fill("25")
            page.get_by_label("Nuova isteresi (°C)").fill("1")
            page.get_by_role("button", name="Salva impostazioni termiche").click()
            expect(page.get_by_label("Valori termici salvati")).to_contain_text("Revisione 1")
            simulator.patch(
                "/__simulation", json={"confirmation_available": False}
            ).raise_for_status()
            finish_fermentation(page)
            navigation.get_by_role("link", name="Dispositivi", exact=True).click()
            page.get_by_role("tab", name="Dispositivi termici", exact=True).click()
            expect(device_card.get_by_role("button", name="Rimuovi", exact=True)).to_be_disabled()
            assert api.get(f"/api/fermentations/{cycle['id']}").json()["fermentation"][
                "thermal_reserved"
            ]
            simulator.patch(
                "/__simulation", json={"confirmation_available": True}
            ).raise_for_status()
            wait_regulation(api, cycle, "stopped")
            device_card.get_by_role("button", name="Modifica", exact=True).click()
            page.get_by_label("Nome del dispositivo termico", exact=True).fill("Fascia rinominata")
            page.get_by_role("button", name="Salva modifiche", exact=True).click()
            renamed_device = page.get_by_role(
                "region", name="Dispositivo termico Fascia rinominata", exact=True
            )
            renamed_device.get_by_role("button", name="Rimuovi", exact=True).click()
            renamed_device.get_by_role("button", name="Conferma rimozione", exact=True).click()
            expect(renamed_device).to_have_count(0)
            page.get_by_role("tab", name="Pillole", exact=True).click()
            pill_card = page.get_by_role("region", name="Pillola Pillola accettazione", exact=True)
            pill_card.get_by_role("button", name="Rinomina", exact=True).click()
            page.get_by_label("Nome della pillola", exact=True).fill("Pillola rinominata")
            page.get_by_role("button", name="Salva nome", exact=True).click()
            renamed_pill = page.get_by_role("region", name="Pillola Pillola rinominata", exact=True)
            renamed_pill.get_by_role("button", name="Rimuovi", exact=True).click()
            renamed_pill.get_by_role("button", name="Conferma rimozione", exact=True).click()
            expect(renamed_pill).to_have_count(0)
            bridge.wait_message("pills=1")
            assert [row["id"] for row in api.get("/api/bridge/pills").json()["pills"]] == [
                monitor_pill["id"]
            ]
            original = api.get(f"/api/fermentations/{cycle['id']}/readings").json()["readings"]
            assert len(original) == 3
            navigation.get_by_role("link", name="Archivio", exact=True).click()
            page.get_by_role("button", name="Apri IPA accettazione", exact=False).click()
            page.reload()
            show_management(page)
            assignments = page.get_by_role("region", name="Associazioni della fermentazione")
            expect(assignments).to_contain_text("Pillola accettazione")
            expect(assignments).to_contain_text("Fascia accettazione")
            page.get_by_role("tab", name="Andamento", exact=True).click()
            dialog = open_raw_readings(page)
            dialog.get_by_role("combobox", name="Periodo").select_option("all")
            assert_csv_matches(page, original)
            close_raw_readings(page)
            assert (
                api.get(f"/api/fermentations/{monitor['id']}").json()["fermentation"]["status"]
                == "active"
            )
            assert simulator.get("/api/v1/state").json()["actual_mode"] == "off"
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            if directory := os.environ.get("HACKBREW_SCREENSHOT_DIR"):
                page.screenshot(
                    path=Path(directory) / f"console-journey-{width}.png", full_page=True
                )
        finally:
            bridge.stop()
