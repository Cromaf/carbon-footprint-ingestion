"""One-off: call the real GFN API and save responses as test fixtures + print their shape.

Usage:  python scripts/sample_api.py
Writes: tests/fixtures/years.json, tests/fixtures/data_all_2010_EFConsTotGHA.json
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
    if isinstance(payload, dict):
        print("keys:", list(payload))
        return
    if not isinstance(payload, list) or not payload:
        print(repr(payload)[:500])
        return
    print("length:", len(payload))
    print("first item:", json.dumps(payload[0], indent=2)[:1500])
    if isinstance(payload[0], dict):
        keys = Counter(k for row in payload for k in row)
        nulls = Counter(k for row in payload for k, v in row.items() if v is None)
        types = {k: sorted({type(r.get(k)).__name__ for r in payload}) for k in keys}
        print("key presence:", dict(keys))
        print("null counts:", dict(nulls))
        print("value types:", types)


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    client = GFNClient(Settings.from_env())
    FIXTURES.mkdir(parents=True, exist_ok=True)
    for name, payload in [
        ("years", client.get_years()),
        ("data_all_2010_EFConsTotGHA", client.get_data("all", [2010], "EFConsTotGHA")),
    ]:
        (FIXTURES / f"{name}.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
        describe(name, payload)


if __name__ == "__main__":
    main()
