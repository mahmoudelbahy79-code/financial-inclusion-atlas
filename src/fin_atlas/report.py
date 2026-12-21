"""Render the static dashboard (docs/index.html)."""
from __future__ import annotations

import pathlib

import pandas as pd

CSS = """
:root{--ink:#1b2430;--muted:#5b6572;--line:#e4e7eb;--accent:#c2410c;--bg:#ffffff;--soft:#f8f9fb}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.62 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,Roboto,Helvetica,Arial,sans-serif}
.wrap{max-width:940px;margin:0 auto;padding:52px 24px 80px}
h1{font-size:35px;line-height:1.15;margin:0 0 10px;letter-spacing:-.022em}
h2{font-size:21px;margin:52px 0 12px;letter-spacing:-.01em}
h3{font-size:16px;margin:26px 0 6px}
p,li{color:#2b3542}
.lede{font-size:18px;color:var(--muted);margin:0 0 30px;max-width:44em}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin:30px 0}
.kpi{background:var(--soft);border:1px solid var(--line);border-radius:10px;padding:14px 16px}
.kpi b{display:block;font-size:25px;letter-spacing:-.02em}
.kpi span{font-size:13px;color:var(--muted)}
figure{margin:26px 0}
img{width:100%;height:auto;border:1px solid var(--line);border-radius:10px}
figcaption{font-size:13px;color:var(--muted);margin-top:8px}
table{border-collapse:collapse;width:100%;font-size:14px;margin:14px 0}
th,td{text-align:left;padding:7px 10px;border-bottom:1px solid var(--line)}
th{font-size:12px;text-transform:uppercase;letter-spacing:.04em;color:var(--muted)}
td.num{text-align:right;font-variant-numeric:tabular-nums}
tr.egypt td{background:#fff4ed;font-weight:600}
code{background:var(--soft);border:1px solid var(--line);border-radius:4px;padding:1px 5px;font-size:13px}
.note{background:var(--soft);border-left:3px solid var(--accent);padding:14px 18px;border-radius:0 8px 8px 0;font-size:15.5px;margin:26px 0}
footer{margin-top:60px;padding-top:20px;border-top:1px solid var(--line);font-size:13px;color:var(--muted)}
a{color:var(--accent)}
"""


def _table(frame: pd.DataFrame, columns: dict[str, str], highlight: str | None = None) -> str:
    head = "".join(f"<th>{label}</th>" for label in columns.values())
    rows = []
    for _, row in frame.iterrows():
        css = ' class="egypt"' if highlight and row.get("country_code") == highlight else ""
        cells = []
        for column in columns:
            value = row[column]
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                cells.append(f'<td class="num">{value:,.1f}</td>')
            else:
                cells.append(f"<td>{value}</td>")
        rows.append(f"<tr{css}>{''.join(cells)}</tr>")
    return f"<table><thead><tr>{head}</tr></thead><tbody>{''.join(rows)}</tbody></table>"


def build_report(panel: pd.DataFrame, summary: dict, docs_dir: pathlib.Path | str = "docs") -> pathlib.Path:
    docs = pathlib.Path(docs_dir)
    docs.mkdir(parents=True, exist_ok=True)
    assets = docs / "assets"

    gap_frame = panel.dropna(subset=["coverage_gap"])
    top_gap = gap_frame.nlargest(10, "coverage_gap")[
        ["country", "country_code", "year", "account_ownership", "internet_users", "coverage_gap"]
    ]
    dormancy = panel.dropna(subset=["dormancy_gap"]).nlargest(6, "dormancy_gap")[
        ["country", "account_ownership", "digital_payments", "dormancy_gap"]
    ]
    egypt_rows = panel[panel["country_code"] == "EGY"][
        ["country", "year", "account_ownership", "internet_users", "digital_payments",
         "account_ownership_poorest40", "coverage_gap", "dormancy_gap"]
    ]

    country_columns = {
        "country": "Country",
        "year": "Year",
        "account_ownership": "Account %",
        "internet_users": "Internet %",
        "coverage_gap": "Gap (pp)",
    }
    dormancy_columns = {
        "country": "Country",
        "account_ownership": "Account %",
        "digital_payments": "Digital payment %",
        "dormancy_gap": "Account, no payment (pp)",
    }

    model_rows = pd.DataFrame(
        {
            "term": ["Internet users (pp)", "log GDP per capita", "R²", "Observations"],
            "model_1": [
                f"{summary['slope_simple']:.3f}",
                "not included",
                f"{summary['r2_simple']:.3f}",
                f"{summary['modelled']}",
            ],
            "model_2": [
                f"{summary['coefficients']['internet_users']:.3f} (t {summary['t_stats']['internet_users']:.2f})",
                f"{summary['coefficients']['log_gdp_per_capita']:.2f} (t {summary['t_stats']['log_gdp_per_capita']:.2f})",
                f"{summary['r2']:.3f}",
                f"{summary['modelled']}",
            ],
        }
    )

    images = {p.name for p in assets.glob("*.png")}

    def figure(name: str, caption: str) -> str:
        if name not in images:
            return ""
        return f'<figure><img src="assets/{name}" alt="{name}"><figcaption>{caption}</figcaption></figure>'

    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Financial Inclusion Atlas</title>
<style>{CSS}</style>
</head>
<body>
<div class="wrap">
<h1>Connectivity is not the constraint</h1>
<p class="lede">Account ownership, internet access and income across {summary['countries']} economies,
built from World Bank data by an open, tested pipeline. The question: when people get online, do they
get a bank account too?</p>

<div class="kpis">
  <div class="kpi"><b>{summary['countries']}</b><span>economies in the panel</span></div>
  <div class="kpi"><b>{summary['median_account']:.0f}%</b><span>median account ownership</span></div>
  <div class="kpi"><b>{summary['median_dormancy']:.0f} pp</b><span>median account holders without a digital payment</span></div>
  <div class="kpi"><b>{summary['r2']:.2f}</b><span>R² with access and income together</span></div>
</div>

<p class="note"><b>Egypt, {summary['egypt_year']}.</b> {summary['egypt_internet']:.0f}% of adults use the
internet, but only {summary['egypt_account']:.0f}% hold an account. Account ownership is
<b>{abs(summary['egypt_residual']):.0f} percentage points below</b> what its income and connectivity alone
would predict, and lower than {100 - summary['egypt_percentile']:.0f}% of the economies here.</p>

<h2>1. Two models, one uncomfortable result</h2>
<p>On its own, internet access tracks account ownership closely: a slope of
{summary['slope_simple']:.2f} and an R² of {summary['r2_simple']:.2f} across {summary['modelled']} economies.
Add income, and the picture changes. The coefficient on internet users falls to
{summary['coefficients']['internet_users']:.2f} with a t-statistic of
{summary['t_stats']['internet_users']:.2f}: statistically indistinguishable from zero. Income, at
{summary['coefficients']['log_gdp_per_capita']:.2f} per log point, carries the model.</p>
<p>The two regressors are correlated (variance inflation factor
{summary['vif']['internet_users']:.1f}), so the standard errors are wide, and the honest reading is
narrow: <b>in a cross-section of countries, connectivity adds little once income is in the model</b>.
Being online is close to a necessary condition for a digital account; it is nowhere near a sufficient one.</p>
{_table(model_rows, {"term": "Term", "model_1": "Model 1: access only", "model_2": "Model 2: access + income"})}
{figure('account-vs-internet.png', 'Each dot is a country at its most recent Global Findex round; the line is the fitted model at mean income. The vertical distance from the line is what access and income leave unexplained.')}

<h2>2. Where access does not become an account</h2>
<p>The residual is the interesting quantity. Countries far above the line turn connectivity into
accounts: mobile money, agent banking, digital ID. Countries far below it have the pipes but not the
plumbing. The ten widest gaps between internet penetration and account ownership:</p>
{figure('coverage-gap.png', 'Internet users minus account ownership, in percentage points, latest survey round. Egypt is highlighted.')}
{_table(top_gap, country_columns, highlight="EGY")}

<h2>3. An account is not a working account</h2>
<p>Owning an account and using it are different facts. Comparing account ownership with the share of
adults who made or received a digital payment in the past year separates the two. The median economy
in the panel has {summary['median_dormancy']:.0f} percentage points of account holders who did not pay
digitally in the past year; India, with near-universal account ownership, sits about
{dormancy['dormancy_gap'].iloc[0]:.0f} points below the diagonal.</p>
{figure('account-vs-usage.png', 'The dashed line is perfect conversion: every account holder also makes digital payments. Distance below the line is dormancy.')}
{_table(dormancy, dormancy_columns)}

<h2>4. Who is left out inside the country</h2>
<p>National averages hide the distribution. Egypt's poorest 40% hold accounts at
{summary['egypt_poorest']:.0f}%, {summary['egypt_poorest_gap']:.0f} points below the national rate, and
the male-female gap is {summary['egypt_gender_gap']:.0f} points. Across the Middle East and North Africa
the gender gap ranges from a few points to more than forty.</p>
{figure('gender-gap-mena.png', 'Male minus female account ownership across Middle East and North Africa.')}
{_table(egypt_rows, {"country": "Country", "year": "Year", "account_ownership": "Account %", "internet_users": "Internet %", "digital_payments": "Digital payment %", "account_ownership_poorest40": "Poorest 40% account %", "coverage_gap": "Access gap (pp)", "dormancy_gap": "Dormancy (pp)"}, highlight="EGY")}

<h2>5. Methods, sources and limits</h2>
<ul>
<li><b>Data.</b> World Bank World Development Indicators through the public API, no key:
<code>FX.OWN.TOTL.ZS</code> (account ownership), <code>FX.OWN.TOTL.FE.ZS</code> and
<code>FX.OWN.TOTL.MA.ZS</code> (female, male), <code>FX.OWN.TOTL.40.ZS</code> (poorest 40%),
<code>g20.any</code> (made or received a digital payment), <code>IT.NET.USER.ZS</code> (internet users),
<code>IT.CEL.SETS.P2</code> (mobile subscriptions), <code>NY.GDP.PCAP.PP.CD</code> (GDP per capita, PPP).
The account and payment indicators come from the Global Findex survey, fielded in rounds (2011, 2014,
2017, 2021, and the 2025 round published as 2024 data).</li>
<li><b>One row per country</b>, at its most recent round, with the explanatory variables read from the
same calendar year. Nothing is interpolated; a missing value stays missing and the models use complete
cases only.</li>
<li><b>Aggregates removed.</b> Regional and income-group aggregates are dropped so they cannot
double-count real economies.</li>
<li><b>What this cannot say.</b> None of this is causal. Rich countries have both better connectivity
and deeper banking systems, and a cross-section cannot separate the two. Survey self-reports undercount
informal saving, and mobile-money accounts count as accounts in the Findex definition.</li>
<li><b>Reproducibility.</b> <code>make data</code> re-fetches the snapshot, <code>make report</code>
rebuilds this page, and CI rebuilds both and fails if the committed snapshot or page changes.</li>
</ul>

<footer>Generated by <code>python -m fin_atlas all</code> from
<a href="https://github.com/mahmoudelbahy79-code/financial-inclusion-atlas">financial-inclusion-atlas</a>.
Data: World Bank WDI / Global Findex (CC BY 4.0). Analysis and code: MIT.</footer>
</div>
</body>
</html>
"""
    path = docs / "index.html"
    path.write_text(html, encoding="utf-8")
    return path
