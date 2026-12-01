"""Compare a downloaded CSV with original readings from the public history API."""

import csv
from typing import Any

from playwright.sync_api import Page


def assert_csv_matches(page: Page, expected: list[dict[str, Any]]) -> None:
    dialog = page.get_by_role("dialog", name="Dati grezzi", exact=True)
    with page.expect_download() as download:
        dialog.get_by_role("button", name="Scarica CSV", exact=True).click()
    with download.value.path().open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == len(expected)
    for row, reading in zip(rows, expected, strict=True):
        assert row.keys() == reading.keys()
        for field, value in reading.items():
            if isinstance(value, bool):
                assert row[field] == str(value).lower()
            elif isinstance(value, (int, float)):
                assert float(row[field]) == value
            else:
                assert row[field] == (value if value is not None else "")
