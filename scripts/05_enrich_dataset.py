# -*- coding: utf-8 -*-
"""
05_enrich_dataset.py — Αναλυτικός εμπλουτισμός για το European Digital
Inclusion Monitor.

Είσοδος : clean/eurostat_digital_clean.csv (784 γραμμές, 4 δείκτες)
Έξοδος  : clean/digital_inclusion_enriched.csv

Νέες στήλες ανά (χώρα, έτος, δείκτη) — ορισμοί στο docs/methodology.md:
  eu_average        τιμή EU27_2020 για το ίδιο (δείκτης, έτος)
  gap_from_eu       value - eu_average (ωμή αριθμητική διαφορά, με πρόσημο)
  yoy_change        μεταβολή από την ΠΡΟΗΓΟΥΜΕΝΗ ΔΙΑΘΕΣΙΜΗ παρατήρηση
  years_span        πόσα έτη καλύπτει το yoy_change (1=ετήσιο, 2=διετές...)
  total_change      μεταβολή από το πρώτο διαθέσιμο έτος της χώρας (πρώτο=0)
  rank_in_year      1 = ΚΑΛΥΤΕΡΗ χώρα στο έτος (direction-aware, βλ. POLARITY)
  quartile_in_year  Q1 (top) ... Q4 (bottom), = ceil(4*rank/n χωρών με τιμή)
  improvement_vs_eu total_change χώρας - μεταβολή ΕΕ στο ίδιο παράθυρο ετών
  inclusion_flag    On track / Catching up / At risk — ΜΟΝΟ στο πιο πρόσφατο
                    έτος κάθε δείκτη (illustrative, όχι επιστημονικός δείκτης)

Αποφάσεις (notes.md 2026-07-06): eu_average = επίσημο EU27_2020 aggregate
(σταθμισμένο με πληθυσμό)· direction-aware χειρισμός του "No digital skills"
(υψηλό = κακό)· yoy από προηγούμενη διαθέσιμη παρατήρηση· παράθυρο βελτίωσης
για το flag = όλη η περίοδος. Γραμμές EU27_2020: μόνο eu_average/yoy/
total_change — όχι gap, rank, quartile, flag (δεν είναι χώρα).
"""

import numpy as np
import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
IN_FILE = PROJECT_ROOT / "clean" / "eurostat_digital_clean.csv"
OUT_FILE = PROJECT_ROOT / "clean" / "digital_inclusion_enriched.csv"

EU = "EU27_2020"

# Φορά κάθε δείκτη: True = υψηλότερη τιμή είναι καλύτερη.
# Στο "No digital skills" ισχύει το ανάποδο — χωρίς αυτό, η χειρότερη χώρα
# θα έβγαινε "πρωταθλήτρια" στα rankings.
HIGHER_IS_BETTER = {
    "Internet use in the last 3 months": True,
    "Ever used the internet": True,
    "At least basic digital skills": True,
    "No digital skills": False,
}

df = pd.read_csv(IN_FILE)
assert set(df["indicator"].unique()) == set(HIGHER_IS_BETTER), \
    "Δείκτης χωρίς δηλωμένη φορά — συμπλήρωσε το HIGHER_IS_BETTER"

# ---------------------------------------------------------------------------
# 1. eu_average: η τιμή της γραμμής EU27_2020 ανά (δείκτης, έτος),
#    "απλωμένη" σε όλες τις γραμμές μέσω merge.
# ---------------------------------------------------------------------------
eu_ref = (
    df[df["country_code"] == EU]
    .loc[:, ["indicator", "year", "value"]]
    .rename(columns={"value": "eu_average"})
)
df = df.merge(eu_ref, on=["indicator", "year"], how="left")

# ---------------------------------------------------------------------------
# 2. gap_from_eu — μόνο για χώρες (για το EU27 θα ήταν εξ ορισμού 0)
# ---------------------------------------------------------------------------
is_country = df["country_code"] != EU
df["gap_from_eu"] = np.where(is_country, df["value"] - df["eu_average"], np.nan)

# ---------------------------------------------------------------------------
# 3-5. Υπολογισμοί στον χρόνο, ανά (χώρα, δείκτη), μόνο σε μη-κενές τιμές:
#    yoy_change (από προηγούμενη ΔΙΑΘΕΣΙΜΗ παρατήρηση), years_span,
#    total_change (από πρώτο διαθέσιμο έτος), improvement_vs_eu.
# ---------------------------------------------------------------------------
df = df.sort_values(["indicator", "country_code", "year"], ignore_index=True)

def add_time_calcs(group: pd.DataFrame) -> pd.DataFrame:
    """Δουλεύει πάνω σε μία (χώρα, δείκτη) χρονοσειρά."""
    obs = group["value"].notna()                # η Γαλλία 2020 μένει απέξω
    vals = group.loc[obs, "value"]
    yrs = group.loc[obs, "year"]

    group.loc[obs, "yoy_change"] = vals.diff()          # NaN στο πρώτο έτος
    group.loc[obs, "years_span"] = yrs.diff()           # 2 στα διετή skills
    group.loc[obs, "total_change"] = vals - vals.iloc[0]  # πρώτο έτος = 0

    # Μεταβολή της ΕΕ στο ίδιο παράθυρο (από το πρώτο έτος ΤΗΣ ΧΩΡΑΣ έως εδώ)
    eu_now = group.loc[obs, "eu_average"]
    eu_at_start = group.loc[obs, "eu_average"].iloc[0]
    group.loc[obs, "improvement_vs_eu"] = (
        group.loc[obs, "total_change"] - (eu_now - eu_at_start)
    )
    return group

df = df.groupby(["indicator", "country_code"], group_keys=False)[df.columns] \
       .apply(add_time_calcs)
df.loc[~is_country, ["gap_from_eu", "improvement_vs_eu"]] = np.nan

# ---------------------------------------------------------------------------
# 6-7. rank_in_year & quartile_in_year — direction-aware, χωρίς το EU27,
#    μόνο χώρες με τιμή. Ισοβαθμίες: "ολυμπιακή" κατάταξη (method="min").
# ---------------------------------------------------------------------------
def add_rankings(group: pd.DataFrame) -> pd.DataFrame:
    """Δουλεύει πάνω σε ένα (δείκτης, έτος)."""
    higher_better = HIGHER_IS_BETTER[group["indicator"].iloc[0]]
    rankable = (group["country_code"] != EU) & group["value"].notna()
    ranks = group.loc[rankable, "value"].rank(
        ascending=not higher_better, method="min"
    )
    group.loc[rankable, "rank_in_year"] = ranks
    n = rankable.sum()                          # 27 συνήθως, 26 το 2020 (FR)
    group.loc[rankable, "quartile_in_year"] = (
        "Q" + np.ceil(4 * ranks / n).astype(int).astype(str)
    )
    return group

df = df.groupby(["indicator", "year"], group_keys=False)[df.columns] \
       .apply(add_rankings)

# ---------------------------------------------------------------------------
# 8. inclusion_flag — ΜΟΝΟ στο πιο πρόσφατο έτος κάθε δείκτη, ανά χώρα:
#    On track    : καλύτερα από τον EU μέσο (direction-aware)
#    Catching up : χειρότερα από EU, ΑΛΛΑ βελτιώνεται γρηγορότερα από την ΕΕ
#    At risk     : χειρότερα από EU ΚΑΙ πιο αργή βελτίωση
#    Illustrative flag — απλός, ρητός κανόνας, όχι επιστημονικός δείκτης.
# ---------------------------------------------------------------------------
latest = df.groupby("indicator")["year"].transform("max")
flaggable = (df["year"] == latest) & is_country & df["value"].notna()

higher_better = df["indicator"].map(HIGHER_IS_BETTER)
# direction-aware "καλύτερα από ΕΕ" και "βελτιώνεται γρηγορότερα":
better_than_eu = np.where(higher_better, df["gap_from_eu"] > 0,
                                         df["gap_from_eu"] < 0)
faster_than_eu = np.where(higher_better, df["improvement_vs_eu"] > 0,
                                         df["improvement_vs_eu"] < 0)

df["inclusion_flag"] = np.select(
    [flaggable & better_than_eu,
     flaggable & ~better_than_eu & faster_than_eu,
     flaggable & ~better_than_eu & ~faster_than_eu],
    ["On track", "Catching up", "At risk"],
    default=None,
)

# ---------------------------------------------------------------------------
# Στρογγυλοποίηση υπολογισμένων στηλών & εξαγωγή
# ---------------------------------------------------------------------------
for col in ["eu_average", "gap_from_eu", "yoy_change", "total_change",
            "improvement_vs_eu"]:
    df[col] = df[col].round(2)
df["years_span"] = df["years_span"].astype("Int64")
df["rank_in_year"] = df["rank_in_year"].astype("Int64")

# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------
assert df["eu_average"].notna().all(), "Γραμμή χωρίς eu_average"

# Γνωστή τιμή-αγκύρωση: Ελλάδα 2023, internet use → gap = 85.01-91.44 = -6.43
el23 = df.query("country_code=='EL' & year==2023 & "
                "indicator=='Internet use in the last 3 months'")
assert abs(el23["gap_from_eu"].iloc[0] - (-6.43)) < 0.01, "Λάθος gap Ελλάδας!"

# Κάθε (δείκτης, έτος) πρέπει να έχει rank που ξεκινά από 1
for (ind, yr), g in df[df["rank_in_year"].notna()].groupby(["indicator", "year"]):
    assert g["rank_in_year"].min() == 1, f"Δεν υπάρχει rank 1 σε {ind}/{yr}"

# Direction-aware έλεγχος: στο "No digital skills" 2025 η Ρουμανία (19.71,
# χειρότερη τιμή) πρέπει να είναι ΤΕΛΕΥΤΑΙΑ, όχι πρώτη
ro = df.query("country_code=='RO' & year==2025 & indicator=='No digital skills'")
assert ro["rank_in_year"].iloc[0] == 27, "Η πολικότητα δεν εφαρμόστηκε!"
assert ro["inclusion_flag"].iloc[0] in ("At risk", "Catching up")

# Το flag υπάρχει ΜΟΝΟ στο τελευταίο έτος κάθε δείκτη
flagged = df[df["inclusion_flag"].notna()]
assert (flagged["year"] == flagged.groupby("indicator")["year"]
        .transform("max")).all()
assert df.loc[df["country_code"] == EU, "inclusion_flag"].isna().all()

print("Validation OK")
print(f"\nΓραμμές: {len(df)}  |  Flags στο πιο πρόσφατο έτος:")
print(flagged.groupby(["indicator", "inclusion_flag"]).size().to_string())

df.to_csv(OUT_FILE, index=False, encoding="utf-8")
print(f"\nΓράφτηκε: {OUT_FILE}")

# ---------------------------------------------------------------------------
# Spot-checks: Ελλάδα (η ιστορία μας), Δανία (top), Ρουμανία (bottom+παράδοξο)
# ---------------------------------------------------------------------------
cols = ["year", "indicator", "value", "eu_average", "gap_from_eu",
        "yoy_change", "total_change", "rank_in_year", "quartile_in_year",
        "improvement_vs_eu", "inclusion_flag"]
for code in ["EL", "DK", "RO"]:
    print(f"\n=== {code} — internet use (3μηνο) ===")
    print(df.query(f"country_code=='{code}' & "
                   "indicator=='Internet use in the last 3 months'")[cols]
          .to_string(index=False))
    print(f"=== {code} — at least basic digital skills ===")
    print(df.query(f"country_code=='{code}' & "
                   "indicator=='At least basic digital skills'")[cols]
          .to_string(index=False))
