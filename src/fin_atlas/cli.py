"""Command line entry point: python -m fin_atlas [fetch|build|report|all]."""
from __future__ import annotations

import argparse
import pathlib

import pandas as pd

from . import analysis, charts, fetch, panel, report

ROOT = pathlib.Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
PANEL = ROOT / "data" / "panel.csv"
DOCS = ROOT / "docs"


def cmd_fetch(_: argparse.Namespace) -> None:
    print("Fetching World Bank indicators")
    fetch.fetch_all(RAW)


def cmd_build(_: argparse.Namespace) -> None:
    frame = panel.build_panel(RAW)
    panel.write_panel(frame, PANEL)
    print(f"Panel written to {PANEL} ({len(frame)} economies)")


def cmd_report(_: argparse.Namespace) -> None:
    frame = pd.read_csv(PANEL)
    summary = analysis.summarise(frame)
    assets = DOCS / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    model = analysis.fit_account_model(frame)
    charts.scatter_account_vs_internet(model, assets)
    charts.gap_bars(frame, assets)
    charts.egypt_trend(RAW, assets)
    charts.gender_gap_bars(frame, assets)
    charts.dormancy_scatter(frame, assets)
    path = report.build_report(frame, summary, DOCS)
    print(f"Report written to {path}")
    print(f"  R2={summary['r2']:.3f} n={summary['modelled']} egypt_gap={summary['egypt_gap']:.1f}pp")


def cmd_all(args: argparse.Namespace) -> None:
    cmd_fetch(args)
    cmd_build(args)
    cmd_report(args)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="fin_atlas", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, function in (("fetch", cmd_fetch), ("build", cmd_build), ("report", cmd_report), ("all", cmd_all)):
        sub.add_parser(name).set_defaults(func=function)
    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
