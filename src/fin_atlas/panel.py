"""Turn raw indicator snapshots into one analysis panel.

Rule that keeps the panel honest: every row is one country at its most recent
survey round (the Global Findex is fielded roughly every three years), and the
explanatory variables are read from that same calendar year. Nothing is
interpolated or carried across years; a missing value stays missing.
"""
from __future__ import annotations

import pathlib

import pandas as pd

from .fetch import INDICATORS

PANEL_COLUMNS = [
    "country_code",
    "country",
    "region",
    "income_level",
    "year",
    "account_ownership",
    "account_ownership_female",
    "account_ownership_male",
    "account_ownership_poorest40",
    "digital_payments",
    "internet_users",
    "mobile_subscriptions",
    "gdp_per_capita_ppp",
    "coverage_gap",
    "gender_gap",
    "dormancy_gap",
    "poorest_gap",
]


def _read(raw: pathlib.Path, name: str) -> pd.DataFrame:
    return pd.read_csv(raw / f"{name}.csv")


def build_panel(raw_dir: pathlib.Path | str = "data/raw") -> pd.DataFrame:
    raw = pathlib.Path(raw_dir)
    frames = {name: _read(raw, name) for name in INDICATORS}
    countries = _read(raw, "countries")

    anchor = frames["account_ownership"]
    latest_idx = anchor.groupby("country_code")["year"].idxmax()
    panel = anchor.loc[latest_idx, ["country_code", "year", "value"]].rename(
        columns={"value": "account_ownership"}
    )

    for name in INDICATORS:
        if name == "account_ownership":
            continue
        other = frames[name][["country_code", "year", "value"]].rename(
            columns={"value": name}
        )
        panel = panel.merge(other, on=["country_code", "year"], how="left")

    panel = panel.merge(countries, on="country_code", how="inner")
    panel["region"] = panel["region"].str.strip()
    panel["income_level"] = panel["income_level"].str.strip()
    panel["coverage_gap"] = panel["internet_users"] - panel["account_ownership"]
    panel["gender_gap"] = panel["account_ownership_male"] - panel["account_ownership_female"]
    # account holders who did not make or receive a digital payment in the past year
    panel["dormancy_gap"] = panel["account_ownership"] - panel["digital_payments"]
    # how far the poorest 40% sit below the national account-ownership rate
    panel["poorest_gap"] = panel["account_ownership"] - panel["account_ownership_poorest40"]
    panel = panel[PANEL_COLUMNS].sort_values("country_code").reset_index(drop=True)
    return panel


def write_panel(panel: pd.DataFrame, out_path: pathlib.Path | str = "data/panel.csv") -> None:
    out = pathlib.Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    panel.round(3).to_csv(out, index=False)
