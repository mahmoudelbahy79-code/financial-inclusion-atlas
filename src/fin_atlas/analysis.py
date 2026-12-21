"""Pure analysis functions: no network, no plotting, no file I/O.

Everything here takes plain pandas/numpy inputs so it can be unit tested
against small fixtures.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def latest_row_per_country(frame: pd.DataFrame, value_column: str) -> pd.DataFrame:
    """One row per country: the most recent year where `value_column` is present."""
    usable = frame.dropna(subset=[value_column])
    if usable.empty:
        return usable
    idx = usable.groupby("country_code")["year"].idxmax()
    return usable.loc[idx].reset_index(drop=True)


def coverage_gap(account_ownership: float, internet_users: float) -> float:
    """Percentage points of internet access not matched by account ownership."""
    return float(internet_users) - float(account_ownership)


def gender_gap(male: float, female: float) -> float:
    """Percentage points by which male account ownership exceeds female."""
    return float(male) - float(female)


def percentile_rank(values, value: float) -> float:
    """Share of values strictly below `value`, as 0-100."""
    array = np.asarray([v for v in values if v == v], dtype=float)
    if array.size == 0:
        return float("nan")
    return float((array < value).mean() * 100.0)


def ols(x, y) -> dict:
    """Ordinary least squares with classical standard errors.

    `x` must already include the intercept column. Returns coefficients,
    standard errors, t-statistics, R-squared, the residual vector and the
    residual standard deviation.
    """
    design = np.asarray(x, dtype=float)
    target = np.asarray(y, dtype=float)
    if design.ndim == 1:
        design = design.reshape(-1, 1)
    n, k = design.shape
    if n <= k:
        raise ValueError("need more observations than parameters")
    beta, *_ = np.linalg.lstsq(design, target, rcond=None)
    residuals = target - design @ beta
    ss_res = float(residuals @ residuals)
    ss_tot = float(((target - target.mean()) ** 2).sum())
    r2 = 1.0 - ss_res / ss_tot if ss_tot > 0 else float("nan")
    dof = n - k
    sigma2 = ss_res / dof
    xtx_inv = np.linalg.pinv(design.T @ design)
    covariance = sigma2 * xtx_inv
    standard_errors = np.sqrt(np.clip(np.diag(covariance), 0, None))
    with np.errstate(divide="ignore", invalid="ignore"):
        t_stats = beta / standard_errors
    return {
        "coefficients": beta.tolist(),
        "standard_errors": standard_errors.tolist(),
        "t_stats": t_stats.tolist(),
        "r2": r2,
        "n": int(n),
        "residuals": residuals.tolist(),
        "residual_std": float(np.sqrt(sigma2)),
    }


def variance_inflation(design) -> list[float]:
    """Variance inflation factors for every column except the first (intercept)."""
    matrix = np.asarray(design, dtype=float)
    if matrix.ndim == 1:
        matrix = matrix.reshape(-1, 1)
    factors: list[float] = []
    for j in range(1, matrix.shape[1]):
        others = np.delete(matrix, j, axis=1)
        target = matrix[:, j]
        fit = ols(others, target)
        r2 = min(max(fit["r2"], 0.0), 1.0 - 1e-12)
        factors.append(1.0 / (1.0 - r2))
    return factors


def regression_frame(panel: pd.DataFrame) -> pd.DataFrame:
    """Rows usable for the account-ownership model, with a log-income column."""
    usable = panel.dropna(
        subset=["account_ownership", "internet_users", "gdp_per_capita_ppp"]
    ).copy()
    usable = usable[usable["gdp_per_capita_ppp"] > 0]
    usable["log_gdp_pc"] = np.log(usable["gdp_per_capita_ppp"])
    return usable


def fit_bivariate(panel: pd.DataFrame) -> dict:
    """account_ownership = b0 + b1 * internet_users, no controls."""
    frame = regression_frame(panel)
    design = np.column_stack([np.ones(len(frame)), frame["internet_users"].to_numpy()])
    result = ols(design, frame["account_ownership"].to_numpy())
    result["labels"] = ["intercept", "internet_users"]
    result["frame"] = frame
    return result


def fit_account_model(panel: pd.DataFrame) -> dict:
    """account_ownership = b0 + b1 * internet_users + b2 * log(gdp per capita)."""
    frame = regression_frame(panel)
    design = np.column_stack(
        [np.ones(len(frame)), frame["internet_users"].to_numpy(), frame["log_gdp_pc"].to_numpy()]
    )
    result = ols(design, frame["account_ownership"].to_numpy())
    result["labels"] = ["intercept", "internet_users", "log_gdp_per_capita"]
    result["vif"] = variance_inflation(design)
    result["frame"] = frame.assign(
        fitted=frame["account_ownership"] - result["residuals"],
        residual=result["residuals"],
    )
    return result


def summarise(panel: pd.DataFrame) -> dict:
    """Headline numbers used by the report and the README."""
    simple = fit_bivariate(panel)
    model = fit_account_model(panel)
    frame = model["frame"]
    egypt_model = frame[frame["country_code"] == "EGY"]
    egypt_row = panel[panel["country_code"] == "EGY"]

    def pick(column: str) -> float:
        if egypt_row.empty or column not in egypt_row:
            return float("nan")
        value = egypt_row[column].iloc[0]
        return float(value) if pd.notna(value) else float("nan")

    account = pick("account_ownership")
    return {
        "countries": int(len(panel)),
        "modelled": int(model["n"]),
        "median_account": float(panel["account_ownership"].median()),
        "median_internet": float(panel["internet_users"].median()),
        "median_gap": float(panel["coverage_gap"].median()),
        "median_dormancy": float(panel["dormancy_gap"].median()),
        "r2_simple": simple["r2"],
        "slope_simple": simple["coefficients"][1],
        "r2": model["r2"],
        "residual_std": model["residual_std"],
        "vif": dict(zip(["internet_users", "log_gdp_per_capita"], model["vif"])),
        "coefficients": dict(zip(model["labels"], model["coefficients"])),
        "standard_errors": dict(zip(model["labels"], model["standard_errors"])),
        "t_stats": dict(zip(model["labels"], model["t_stats"])),
        "egypt_year": int(egypt_row["year"].iloc[0]) if len(egypt_row) else 0,
        "egypt_account": account,
        "egypt_internet": pick("internet_users"),
        "egypt_gap": pick("coverage_gap"),
        "egypt_digital": pick("digital_payments"),
        "egypt_dormancy": pick("dormancy_gap"),
        "egypt_poorest": pick("account_ownership_poorest40"),
        "egypt_poorest_gap": pick("poorest_gap"),
        "egypt_gender_gap": pick("gender_gap"),
        "egypt_residual": float(egypt_model["residual"].iloc[0]) if len(egypt_model) else float("nan"),
        "egypt_percentile": percentile_rank(panel["account_ownership"], account) if account == account else float("nan"),
    }
