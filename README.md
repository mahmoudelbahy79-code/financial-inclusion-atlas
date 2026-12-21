# Financial inclusion atlas

I wanted to test the story that connectivity brings banking. If people get online, do they get an
account? I pulled World Bank data for 161 countries and compared two regressions.

Live page: https://mahmoudelbahy79-code.github.io/financial-inclusion-atlas/

[![CI](https://github.com/mahmoudelbahy79-code/financial-inclusion-atlas/actions/workflows/ci.yml/badge.svg)](https://github.com/mahmoudelbahy79-code/financial-inclusion-atlas/actions/workflows/ci.yml)

![Account ownership against internet access](docs/assets/account-vs-internet.png)

## What I found

- Internet access on its own tracks account ownership closely: R2 of 0.52, slope 0.66. Add log GDP per
  capita and the internet coefficient drops to 0.07 with a t-statistic of 0.66, while income holds at
  14.9 (t = 6.37). The two regressors are correlated, with a variance inflation factor of about 5, so
  neither coefficient should be read alone. The honest summary is that being online is close to
  necessary and nowhere near sufficient.
- Egypt in 2024: 74.6% internet users against 43.1% account ownership. That is a 31.5 point gap, and 26
  points below what Egypt's own income and connectivity predict. It sits above only 20% of the
  economies in the panel.
- An account is not a working account. The median economy has about 6 points of account holders who
  made no digital payment in the past year. India is the extreme case: 89.0% account ownership,
  48.5% made or received a digital payment.
- Egypt's poorest 40% hold accounts at 33.1% against a 43.1% national rate, and the male-female gap is
  5.7 points.

![Largest access-to-account gaps](docs/assets/coverage-gap.png)

## How to run

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt

make data      # re-fetch the World Bank snapshot and rebuild data/panel.csv
make report    # rebuild docs/index.html and the charts
make test      # pytest
```

## Data

World Bank World Development Indicators through the public API, no key, CC BY 4.0. Account ownership,
the gender split, the poorest-40% rate and digital payment use come from the Global Findex survey,
which is fielded in rounds: 2011, 2014, 2017, 2021 and the 2025 round published as 2024 data.

| Column | Indicator |
| --- | --- |
| `account_ownership` | `FX.OWN.TOTL.ZS` |
| `account_ownership_female` | `FX.OWN.TOTL.FE.ZS` |
| `account_ownership_male` | `FX.OWN.TOTL.MA.ZS` |
| `account_ownership_poorest40` | `FX.OWN.TOTL.40.ZS` |
| `digital_payments` | `g20.any` |
| `internet_users` | `IT.NET.USER.ZS` |
| `mobile_subscriptions` | `IT.CEL.SETS.P2` |
| `gdp_per_capita_ppp` | `NY.GDP.PCAP.PP.CD` |

## Limitations

- Each country appears once, at its most recent survey round, with the explanatory variables taken from
  the same calendar year. Nothing is interpolated and missing values stay missing, so the models use
  complete cases only, 151 of 161 economies.
- Regional and income-group aggregates are removed so they cannot double-count real economies.
- None of this is causal. Richer countries have both better connectivity and deeper banking systems, and
  a cross-section cannot separate the two.
- Survey self-reports undercount informal saving, and mobile-money accounts count as accounts in the
  Findex definition, so a country with strong mobile money can score high with few bank branches.

CI rebuilds the panel from the committed snapshot on every push and fails if the data changes, so the
published numbers cannot drift from the code that produced them.

## Licence

Code and text: MIT. Data: World Bank, CC BY 4.0.
