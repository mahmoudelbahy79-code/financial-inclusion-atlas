"""Chart rendering. Pure matplotlib, no seaborn dependency."""
from __future__ import annotations

import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

INK = "#1b2430"
ACCENT = "#c2410c"
MUTED = "#6b7280"
GRID = "#e5e7eb"

plt.rcParams.update(
    {
        "figure.dpi": 160,
        "font.size": 9,
        "axes.edgecolor": GRID,
        "axes.labelcolor": INK,
        "axes.titlecolor": INK,
        "axes.titlesize": 11,
        "axes.titleweight": "600",
        "text.color": INK,
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "axes.grid": True,
        "grid.color": GRID,
        "grid.linewidth": 0.7,
        "axes.spines.top": False,
        "axes.spines.right": False,
    }
)


def _save(fig, out_dir: pathlib.Path, name: str) -> pathlib.Path:
    path = out_dir / name
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


def scatter_account_vs_internet(model: dict, out_dir: pathlib.Path) -> pathlib.Path:
    frame = model["frame"]
    fig, ax = plt.subplots(figsize=(6.4, 4.4))
    ax.scatter(
        frame["internet_users"],
        frame["account_ownership"],
        s=16,
        color="#94a3b8",
        alpha=0.75,
        linewidths=0,
        label="Country",
    )
    xs = pd.Series(sorted(frame["internet_users"]))
    b0, b1, b2 = model["coefficients"]
    ys = b0 + b1 * xs + b2 * frame["log_gdp_pc"].mean()
    ax.plot(xs, ys, color=ACCENT, linewidth=1.6, label="Model fit (mean income)")
    egypt = frame[frame["country_code"] == "EGY"]
    if len(egypt):
        ax.scatter(
            egypt["internet_users"],
            egypt["account_ownership"],
            s=70,
            color=ACCENT,
            edgecolor="white",
            linewidth=1.2,
            zorder=5,
            label="Egypt",
        )
        ax.annotate(
            "Egypt",
            (float(egypt["internet_users"].iloc[0]), float(egypt["account_ownership"].iloc[0])),
            textcoords="offset points",
            xytext=(7, -12),
            color=ACCENT,
            fontweight="600",
        )
    ax.set_xlabel("Internet users (% of population, same year)")
    ax.set_ylabel("Account ownership (% age 15+)")
    ax.set_title("Digital access does not become a bank account by itself")
    ax.legend(frameon=False, loc="upper left")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    return _save(fig, out_dir, "account-vs-internet.png")


def gap_bars(panel: pd.DataFrame, out_dir: pathlib.Path, top: int = 15) -> pathlib.Path:
    frame = panel.dropna(subset=["coverage_gap"]).nlargest(top, "coverage_gap")
    frame = frame.sort_values("coverage_gap")
    fig, ax = plt.subplots(figsize=(6.4, 4.6))
    colors = [ACCENT if code == "EGY" else "#94a3b8" for code in frame["country_code"]]
    ax.barh(frame["country"], frame["coverage_gap"], color=colors, height=0.72)
    for y, value in enumerate(frame["coverage_gap"]):
        ax.text(value + 0.8, y, f"{value:.0f}", va="center", fontsize=8, color=MUTED)
    ax.set_xlabel("Internet users minus account ownership (percentage points)")
    ax.set_title(f"Largest access-to-account gaps, latest survey round (top {top})")
    ax.grid(axis="y", visible=False)
    return _save(fig, out_dir, "coverage-gap.png")


def egypt_trend(raw_dir: pathlib.Path, out_dir: pathlib.Path) -> pathlib.Path | None:
    try:
        account = pd.read_csv(raw_dir / "account_ownership.csv")
        internet = pd.read_csv(raw_dir / "internet_users.csv")
    except FileNotFoundError:
        return None
    account = account[account["country_code"] == "EGY"].sort_values("year")
    internet = internet[internet["country_code"] == "EGY"].sort_values("year")
    if account.empty or internet.empty:
        return None
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    ax.plot(internet["year"], internet["value"], color="#94a3b8", marker="o", markersize=3, label="Internet users")
    ax.plot(account["year"], account["value"], color=ACCENT, marker="o", markersize=5, label="Account ownership")
    for _, row in account.iterrows():
        ax.annotate(f"{row['value']:.0f}%", (row["year"], row["value"]), textcoords="offset points",
                    xytext=(0, -14), ha="center", fontsize=8, color=ACCENT)
    ax.set_ylabel("% of population / age 15+")
    ax.set_title("Egypt: internet access grew faster than account ownership")
    ax.legend(frameon=False, loc="upper left")
    ax.set_ylim(0, 100)
    return _save(fig, out_dir, "egypt-trend.png")


def gender_gap_bars(panel: pd.DataFrame, out_dir: pathlib.Path) -> pathlib.Path | None:
    mena = panel[(panel["region"].str.contains("Middle East", na=False)) & panel["gender_gap"].notna()]
    if mena.empty:
        return None
    mena = mena.sort_values("gender_gap")
    fig, ax = plt.subplots(figsize=(6.4, 4.0))
    colors = [ACCENT if code == "EGY" else "#94a3b8" for code in mena["country_code"]]
    ax.barh(mena["country"], mena["gender_gap"], color=colors, height=0.7)
    ax.set_xlabel("Male minus female account ownership (percentage points)")
    ax.set_title("The gender gap in account ownership, Middle East & North Africa")
    ax.grid(axis="y", visible=False)
    return _save(fig, out_dir, "gender-gap-mena.png")


def dormancy_scatter(panel: pd.DataFrame, out_dir: pathlib.Path) -> pathlib.Path | None:
    frame = panel.dropna(subset=["account_ownership", "digital_payments"])
    if frame.empty:
        return None
    fig, ax = plt.subplots(figsize=(6.4, 4.4))
    ax.plot([0, 100], [0, 100], color=GRID, linestyle="--", linewidth=1)
    ax.scatter(frame["account_ownership"], frame["digital_payments"], s=16, color="#94a3b8",
               alpha=0.75, linewidths=0, label="Country")
    egypt = frame[frame["country_code"] == "EGY"]
    if len(egypt):
        ax.scatter(egypt["account_ownership"], egypt["digital_payments"], s=70, color=ACCENT,
                   edgecolor="white", linewidth=1.2, zorder=5, label="Egypt")
        ax.annotate("Egypt", (float(egypt["account_ownership"].iloc[0]), float(egypt["digital_payments"].iloc[0])),
                    textcoords="offset points", xytext=(8, -12), color=ACCENT, fontweight="600")
    ax.set_xlabel("Account ownership (% age 15+)")
    ax.set_ylabel("Made or received a digital payment (% age 15+)")
    ax.set_title("An account is not the same as a working account")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.legend(frameon=False, loc="upper left")
    return _save(fig, out_dir, "account-vs-usage.png")
