"""Unit tests for the analysis layer: no network, no files outside tmp_path."""
from __future__ import annotations

import pathlib

import numpy as np
import pandas as pd
import pytest

from fin_atlas import analysis, panel as panel_module


def make_panel() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "country_code": ["AAA", "BBB", "CCC", "DDD", "EGY"],
            "country": ["Alpha", "Beta", "Gamma", "Delta", "Egypt"],
            "region": ["Test", "Test", "Test", "Test", "Middle East & North Africa"],
            "income_level": ["High income", "High income", "Low income", "Low income", "Lower middle income"],
            "year": [2024, 2024, 2021, 2021, 2024],
            "account_ownership": [95.0, 90.0, 20.0, 30.0, 43.0],
            "account_ownership_female": [94.0, 88.0, 15.0, 22.0, 35.0],
            "account_ownership_male": [96.0, 92.0, 25.0, 38.0, 51.0],
            "internet_users": [97.0, 92.0, 40.0, 55.0, 74.0],
            "account_ownership_poorest40": [90.0, 85.0, 12.0, 18.0, 33.0],
            "digital_payments": [90.0, 84.0, 8.0, 15.0, 36.0],
            "mobile_subscriptions": [120.0, 110.0, 60.0, 80.0, 95.0],
            "gdp_per_capita_ppp": [60000.0, 45000.0, 3000.0, 6000.0, 17000.0],
        }
    ).assign(
        coverage_gap=lambda f: f["internet_users"] - f["account_ownership"],
        gender_gap=lambda f: f["account_ownership_male"] - f["account_ownership_female"],
        dormancy_gap=lambda f: f["account_ownership"] - f["digital_payments"],
        poorest_gap=lambda f: f["account_ownership"] - f["account_ownership_poorest40"],
    )


def test_latest_row_per_country_keeps_newest_non_null_year():
    frame = pd.DataFrame(
        {
            "country_code": ["AAA", "AAA", "AAA", "BBB"],
            "year": [2017, 2021, 2024, 2021],
            "value": [10.0, np.nan, 30.0, 50.0],
        }
    )
    latest = analysis.latest_row_per_country(frame, "value")
    assert len(latest) == 2
    row = latest[latest["country_code"] == "AAA"].iloc[0]
    assert row["year"] == 2024 and row["value"] == 30.0


def test_gaps_are_percentage_point_differences():
    assert analysis.coverage_gap(43.0, 74.0) == pytest.approx(31.0)
    assert analysis.gender_gap(51.0, 35.0) == pytest.approx(16.0)


def test_percentile_rank_is_share_below():
    values = [10, 20, 30, 40]
    assert analysis.percentile_rank(values, 30) == pytest.approx(50.0)
    assert analysis.percentile_rank(values, 5) == pytest.approx(0.0)
    assert analysis.percentile_rank([np.nan, np.nan], 5) != analysis.percentile_rank([np.nan, np.nan], 5)


def test_ols_recovers_an_exact_line():
    x = np.array([[1.0, 0.0], [1.0, 1.0], [1.0, 2.0], [1.0, 3.0]])
    y = 4.0 + 2.5 * x[:, 1]
    result = analysis.ols(x, y)
    assert result["coefficients"][0] == pytest.approx(4.0)
    assert result["coefficients"][1] == pytest.approx(2.5)
    assert result["r2"] == pytest.approx(1.0)
    assert result["n"] == 4
    assert max(abs(r) for r in result["residuals"]) < 1e-9


def test_ols_recovers_known_coefficients_with_noise():
    rng = np.random.default_rng(7)
    n = 400
    internet = rng.uniform(10, 95, n)
    log_gdp = rng.uniform(7, 11, n)
    y = 20 + 0.5 * internet + 9 * log_gdp + rng.normal(0, 1.0, n)
    design = np.column_stack([np.ones(n), internet, log_gdp])
    result = analysis.ols(design, y)
    assert result["coefficients"][1] == pytest.approx(0.5, abs=0.05)
    assert result["coefficients"][2] == pytest.approx(9.0, abs=0.4)
    assert 0.9 < result["r2"] <= 1.0
    assert result["residual_std"] == pytest.approx(1.0, abs=0.15)


def test_model_and_summary_on_a_synthetic_panel():
    frame = make_panel()
    model = analysis.fit_account_model(frame)
    assert model["n"] == 5
    summary = analysis.summarise(frame)
    assert summary["egypt_year"] == 2024
    assert summary["egypt_gap"] == pytest.approx(31.0)
    assert summary["countries"] == 5
    assert summary["egypt_dormancy"] == pytest.approx(7.0)
    assert summary["egypt_poorest_gap"] == pytest.approx(10.0)
    assert set(summary["coefficients"]) == {"intercept", "internet_users", "log_gdp_per_capita"}


def test_build_panel_keeps_one_row_per_country(tmp_path: pathlib.Path):
    raw = tmp_path / "raw"
    raw.mkdir()
    rows = {
        "account_ownership": [("AAA", "Alpha", 2017, 10.0), ("AAA", "Alpha", 2024, 30.0)],
        "internet_users": [("AAA", "Alpha", 2017, 40.0), ("AAA", "Alpha", 2024, 70.0)],
    }
    for name in ("account_ownership", "internet_users"):
        pd.DataFrame(rows[name], columns=["country_code", "country", "year", "value"]).to_csv(
            raw / f"{name}.csv", index=False
        )
    from fin_atlas.fetch import INDICATORS

    for name in INDICATORS:
        if name in rows:
            continue
        pd.DataFrame(
            [("AAA", "Alpha", 2024, 50.0)], columns=["country_code", "country", "year", "value"]
        ).to_csv(raw / f"{name}.csv", index=False)
    pd.DataFrame(
        [("AAA", "Alpha", "Test region", "High income")],
        columns=["country_code", "country", "region", "income_level"],
    ).to_csv(raw / "countries.csv", index=False)

    frame = panel_module.build_panel(raw)
    assert len(frame) == 1
    assert frame.loc[0, "account_ownership"] == 30.0
    assert frame.loc[0, "coverage_gap"] == pytest.approx(40.0)


def test_committed_panel_is_sane():
    path = pathlib.Path(__file__).resolve().parents[1] / "data" / "panel.csv"
    if not path.exists():
        pytest.skip("panel not built yet")
    frame = pd.read_csv(path)
    assert not frame["country_code"].duplicated().any()
    for column in ("account_ownership", "internet_users"):
        values = frame[column].dropna()
        assert values.between(0, 100).all()
