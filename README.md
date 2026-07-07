# European Digital Inclusion Monitor

**Which European countries risk being left behind in digital inclusion — and where is intervention needed?**

An end-to-end BI portfolio project: official Eurostat indicators → Python data
pipeline (cleaning, validation, analytics) → interactive Qlik Sense dashboard.

> 🖥️ **Live demo available on request** — the app runs on Qlik Sense Cloud.
> Screenshots below; full methodology in [`docs/methodology.md`](docs/methodology.md).

![Executive Overview](docs/img/01-executive-overview.png)

---

## The question

The EU's **Digital Decade 2030** programme targets 80 % of citizens with at
least basic digital skills by 2030. Internet *access* has nearly converged
across the EU — but has *competence*? This monitor tracks four Eurostat
indicators (internet use and digital skills, EU-27, 2015–2025) and classifies
each country's position relative to the EU average, in level **and** momentum.

## Key findings

- **Access converged, skills did not.** The best-to-worst country spread in
  internet use collapsed from 41.6 to 13.9 pp (2015→2025); the skills spread
  barely moved (51.4 → 51.8 pp, 2021→2025).
- **The 80 % target looks out of reach on current trends** — the EU stands at
  60.4 % in 2025, gaining +6.5 pp in four years but needing +19.6 pp by 2030.
- **8 countries are "At risk" on basic skills** (below the EU average and
  falling further behind); five of them have *lower* skills in 2025 than 2021.
- **The Romania paradox:** the EU's biggest internet-use gain (+37 pp) yet
  last in basic skills — access alone does not create inclusion.
- **Greece runs at two speeds:** catching up on internet use, At risk on
  skills — and its problem is *low* skills, not *no* skills (a finding that
  only appears when two indicators are combined).

Full list with figures: [`docs/insights_draft.md`](docs/insights_draft.md)

## The pipeline

```
Eurostat (manual download + SDMX dissemination API)
   └─ raw/        immutable source TSVs (never modified)
scripts/
   ├─ 01_explore_raw.py            structure discovery (dimensions, flags, coverage)
   ├─ 03_download_digital_skills.py  API download, refuses to overwrite raw/
   ├─ 04_build_clean_dataset.py    generic cleaner → clean/eurostat_digital_clean.csv
   └─ 05_enrich_dataset.py         analytics → clean/digital_inclusion_enriched.csv
docs/
   ├─ methodology.md               every computed field: formula, rationale, limitations
   └─ insights_draft.md            verified findings feeding the dashboard
```

**Cleaning** (784 rows, tidy/long): Eurostat flags split into a separate
column, `:` → true nulls (kept, so gaps stay visible — France 2020 is a
COVID-19 survey gap, not a zero), EU-27 + official `EU27_2020` aggregate,
validated with hard asserts including a cross-indicator logic check
("used in last 3 months" ≤ "ever used", per country-year).

**Analytics** (9 computed fields): gap vs the EU average, change since first
observation, year-over-year change with explicit time span (the skills survey
is biennial), direction-aware rank and quartile per year, improvement vs the
EU over the same window, and an **inclusion flag** (On track / Catching up /
At risk). One indicator — "No digital skills" — has inverted polarity
(higher = worse); ranks, quartiles and flags account for it.

> **On the inclusion flag:** it is an *illustrative* composite built from two
> published statistics (level vs EU, trend vs EU) with transparent zero
> thresholds — documented as such, not presented as a scientific index.

## The dashboard (Qlik Sense Cloud)

| Sheet | What it answers |
|---|---|
| **Executive Overview** | Where does the EU stand now? Which countries are at risk? (KPIs + flag-coloured map) |
| **Country Comparison** | Where does each country rank vs the EU average? (quartile-coloured bars + ranking table) |
| **Trends** | Who is converging, who is drifting? (time series vs EU line, Digital Decade target line, momentum chart) |
| **Inclusion Status** | Level × momentum quadrants — the flag definition, visualised (scatter + at-risk table) |
| **Key Insights** | The findings in plain language, with an About/methodology note |

![Trends — Greece vs EU](docs/img/02-trends-greece-eu.png)
![Inclusion quadrants](docs/img/03-inclusion-quadrants.png)

Defensive design: every analytical chart carries a calculation condition
(`Count(distinct indicator) = 1`) so mixed-indicator selections show an
instruction instead of a misleading aggregate; KPIs pin their context via set
analysis instead.

## Engineering notes (things that bit, and what they taught)

- **`Sum()` over no rows returns 0, not null** — which once rendered France's
  missing 2020 survey as a plunge to zero. Fixed with `Avg()`/set analysis;
  the gap now renders as an honest break in the line.
- **CSV has no concept of null** — empty cells loaded as empty strings, which
  silently broke `Only()`-based colour expressions. Fixed with `MaxString()`
  + set analysis.
- **Dimension order in Eurostat TSV headers differs per dataset** — the
  pipeline reads structure from the header instead of assuming it.

## Reproducing

```bash
pip install pandas
python scripts/03_download_digital_skills.py   # fetches isoc_sk_dskl_i21 via API
# isoc_ci_ifp_iu.tsv: download the full-dataset TSV from the Eurostat Data
# Browser into raw/ (see docs/methodology.md §1)
python scripts/04_build_clean_dataset.py
python scripts/05_enrich_dataset.py
```

## Data & attribution

Source: **Eurostat**, EU survey on ICT usage in households and by individuals
(datasets `isoc_ci_ifp_iu`, `isoc_sk_dskl_i21`), © European Union, reused under
Eurostat's [open data licence](https://ec.europa.eu/eurostat/about-us/policies/copyright)
(CC BY 4.0). Values are survey estimates; see limitations in
[`docs/methodology.md`](docs/methodology.md).

---

*Built by Stergios Ziliaskopoulos, 2026 — business analyst learning the full
BI workflow in depth. Feedback welcome.*
