"""One-off: call the real GFN API, save responses as test fixtures, print their shape.

Usage:  python scripts/sample_api.py
Writes tests/fixtures/:
  countries.json, types.json, years.json
  data_2010.json  - normal year: full land-type breakdown (incl. carbon) for most countries
  data_2024.json  - estimate year: real countries have `value` only, components NULL
"""

from __future__ import annotations

import json
import logging
from collections import Counter
from pathlib import Path

from gfn_pipeline.config import Settings
from gfn_pipeline.extract import GFNClient

FIXTURES = Path(__file__).resolve().parents[1] / "tests" / "fixtures"


def describe(name: str, payload: object) -> None:
    print(f"\n=== {name}: top-level type = {type(payload).__name__}")
    if not isinstance(payload, list) or not payload:
        print(repr(payload)[:500])
        return
    print("length:", len(payload))
    print("first item:", json.dumps(payload[0])[:400])
    if isinstance(payload[0], dict):
        nulls = Counter(k for row in payload for k, v in row.items() if v is None)
        types = {k: sorted({type(r.get(k)).__name__ for r in payload}) for k in payload[0]}
        print("null counts:", dict(nulls))
        print("value types:", types)


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    settings = Settings.from_env()
    client = GFNClient(settings)
    FIXTURES.mkdir(parents=True, exist_ok=True)
    samples = {
        "countries": client.get_countries(),
        "types": client.get_types(),
        "years": client.get_years(),
        "data_2010": client.get_data(2010, settings.record_codes),
        "data_2024": client.get_data(2024, settings.record_codes),
    }
    for name, payload in samples.items():
        (FIXTURES / f"{name}.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
        describe(name, payload)


if __name__ == "__main__":
    main()
