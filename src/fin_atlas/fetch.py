"""Fetch World Bank indicator snapshots.

The pipeline talks to the public World Bank API (no key needed) and stores one
compact CSV per indicator so the analysis can be rebuilt offline and audited.
"""
from __future__ import annotations

import csv
import json
import pathlib
import time
import urllib.parse
import urllib.request

API = "https://api.worldbank.org/v2"

# Indicator codes are documented at https://data.worldbank.org/indicator/<CODE>
INDICATORS = {
    "account_ownership": "FX.OWN.TOTL.ZS",
    "account_ownership_female": "FX.OWN.TOTL.FE.ZS",
    "account_ownership_male": "FX.OWN.TOTL.MA.ZS",
    "account_ownership_poorest40": "FX.OWN.TOTL.40.ZS",
    "digital_payments": "g20.any",
    "internet_users": "IT.NET.USER.ZS",
    "mobile_subscriptions": "IT.CEL.SETS.P2",
    "gdp_per_capita_ppp": "NY.GDP.PCAP.PP.CD",
}

YEARS = "2011:2024"
FIELDS = ["country_code", "country", "year", "value"]


def _get(url: str, retries: int = 4) -> list:
    last_error: Exception | None = None
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(url, timeout=90) as response:
                return json.load(response)
        except Exception as error:  # network hiccups are expected; retry with backoff
            last_error = error
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"World Bank request failed: {url}") from last_error


def fetch_indicator(code: str, years: str = YEARS) -> list[dict]:
    """Return every non-empty observation for one indicator code."""
    rows: list[dict] = []
    page = 1
    while True:
        query = urllib.parse.urlencode(
            {"format": "json", "per_page": 20000, "page": page, "date": years}
        )
        payload = _get(f"{API}/country/all/indicator/{code}?{query}")
        meta = payload[0]
        for record in payload[1] or []:
            if record["value"] is None:
                continue
            rows.append(
                {
                    "country_code": record["countryiso3code"],
                    "country": record["country"]["value"],
                    "year": int(record["date"]),
                    "value": round(float(record["value"]), 3),
                }
            )
        if page >= int(meta["pages"]):
            break
        page += 1
    return rows


def fetch_countries() -> list[dict]:
    """Country metadata: region and income group (aggregates excluded)."""
    query = urllib.parse.urlencode({"format": "json", "per_page": 400})
    payload = _get(f"{API}/country?{query}")
    countries = []
    for record in payload[1]:
        if record["region"]["id"] == "NA":  # regional and global aggregates
            continue
        countries.append(
            {
                "country_code": record["id"],
                "country": record["name"],
                "region": record["region"]["value"],
                "income_level": record["incomeLevel"]["value"],
            }
        )
    return countries


def _write_csv(path: pathlib.Path, rows: list[dict], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def fetch_all(raw_dir: pathlib.Path | str = "data/raw") -> None:
    raw = pathlib.Path(raw_dir)
    for name, code in INDICATORS.items():
        rows = fetch_indicator(code)
        _write_csv(raw / f"{name}.csv", rows, FIELDS)
        print(f"  {name:<26} {len(rows):>6} observations")
    countries = fetch_countries()
    _write_csv(
        raw / "countries.csv",
        countries,
        ["country_code", "country", "region", "income_level"],
    )
    print(f"  {'countries':<26} {len(countries):>6} economies")
