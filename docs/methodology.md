# European Digital Inclusion Monitor — Methodology

**Purpose.** This document defines every field in `clean/digital_inclusion_enriched.csv`
so that any number shown in the Qlik app can be traced back to a source value
and an explicit formula.

## 1. Data source

| | |
|---|---|
| Provider | Eurostat — EU survey on ICT usage in households and by individuals |
| Datasets | `isoc_ci_ifp_iu` (internet use), `isoc_sk_dskl_i21` (digital skills, DigComp 2.0 / DSK2 methodology) |
| Population | Individuals aged 16–74 |
| Unit | % of individuals (`PC_IND` only — the alternative units use a different denominator and are excluded) |
| Population group | `IND_TOTAL` (all individuals) only |
| Geography | EU-27 Member States + the official `EU27_2020` aggregate (post-Brexit composition) |
| Period | Internet use: 2015–2025 (annual). Digital skills: 2021, 2023, 2025 (biennial; the DSK2 methodology starts in 2021 and is not comparable with earlier skills data) |
| Retrieved | 2026-07-05 (manual download + SDMX dissemination API; see `scripts/03_download_digital_skills.py`) |

### Indicators kept

| Label in data | Eurostat code | Direction |
|---|---|---|
| Internet use in the last 3 months | `I_IU3` | higher = better |
| Ever used the internet | `I_IUEVR` | higher = better |
| At least basic digital skills | `I_DSK2_BAB` | higher = better |
| No digital skills | `I_DSK2_N` | **lower = better** |

"At least basic digital skills" is the headline indicator of the EU **Digital
Decade 2030** programme (target: **80 %** of individuals by 2030).

## 2. Cleaning (summary — full log in `notes.md`)

- Eurostat flags (`u` low reliability, `b` break in series, `e` estimated) are
  stripped from values and kept in a separate `flag` column.
- Missing values (`:`) become empty cells (NaN) and **rows are kept**, so the
  absence of data is visible. The only missing values in scope: **France 2020**
  (survey not conducted, COVID-19), both internet-use indicators.
- Cleaning pipeline: `scripts/04_build_clean_dataset.py`; enrichment:
  `scripts/05_enrich_dataset.py`. Raw files are never modified.

## 3. Computed fields (per country × year × indicator)

All comparisons are **within one indicator**. "EU" below means the official
`EU27_2020` aggregate, which is **population-weighted** (chosen over an
unweighted mean of 27 countries to stay consistent with official EU reporting).

| Field | Formula | Notes |
|---|---|---|
| `eu_average` | value of the `EU27_2020` row for the same (indicator, year) | present on every row |
| `gap_from_eu` | `value − eu_average` | signed, raw arithmetic difference in percentage points (pp). For *No digital skills*, a **negative** gap is good. Null on EU27 rows. |
| `yoy_change` | `value − value at the previous available observation` of the same country & indicator | "Previous available" handles the biennial skills series (2023 vs 2021) and France's missing 2020 (2021 vs 2019). Null at each country's first observation. |
| `years_span` | years covered by `yoy_change` (1 = annual, 2 = biennial…) | makes multi-year steps explicit |
| `total_change` | `value − value at the country's first available year` | 0 at the first observation |
| `rank_in_year` | rank of `value` among the 27 countries within (indicator, year); **rank 1 = best**, direction-aware | EU27 excluded; countries with missing value excluded (2020 ranks cover 26 countries); ties share the better rank ("Olympic" ranking) |
| `quartile_in_year` | `Q⌈4·rank/n⌉` where n = countries ranked that year | Q1 = top quartile, Q4 = bottom |
| `improvement_vs_eu` | `total_change − (EU change over the same window)` | positive = the country improved faster than the EU since its first observation. Direction matters for interpretation (see flag logic). |
| `inclusion_flag` | see below | **only on the latest year of each indicator** |

### `inclusion_flag` — definition

Computed only for the most recent year of each indicator (2025), per country,
direction-aware ("better/worse than EU" is inverted for *No digital skills*):

- **On track** — better than the EU average.
- **Catching up** — worse than the EU average, **but** improving faster than
  the EU over the full observed period.
- **At risk** — worse than the EU average **and** improving more slowly than
  the EU (or moving backwards).

> **Disclaimer — illustrative composite flag.** `inclusion_flag` is a simple,
> transparent classification built from two published statistics (level vs EU,
> trend vs EU). It is **not** a scientific composite indicator: it has no
> weighting, no normalisation, no uncertainty treatment, and the thresholds
> are exactly zero. It is intended to *organise the dashboard narrative*, not
> to rank countries authoritatively.

## 4. Known limitations

1. **Survey data.** Values are self-reported survey estimates with sampling
   error; small year-to-year changes (±1–2 pp) may not be meaningful.
   Reliability flags are kept in `flag`.
2. **Ceiling effect.** Countries near saturation (e.g. Denmark ≈ 99.7 %
   internet use) mechanically show `improvement_vs_eu < 0` because they have
   no room left to grow. This is why the flag checks the level *first*: a
   leader is "On track" regardless of its slope.
3. **Biennial skills series.** Only three observations (2021/2023/2025);
   trend measures for skills rest on few data points.
4. **Break in series.** 12 values carry the `b` flag; comparisons across a
   break should be treated with care.
5. **Weighted average.** `eu_average` is population-weighted, so large Member
   States dominate it; it answers "where is the EU as a whole", not "where is
   the typical Member State".
6. **France 2020** missing (COVID-19): 2020 rankings cover 26 countries and
   France's 2021 `yoy_change` spans two years (`years_span` = 2).
