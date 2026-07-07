# -*- coding: utf-8 -*-
"""
04_build_clean_dataset.py — Ενιαίο clean αρχείο από ΔΥΟ Eurostat datasets.

Είσοδος : raw/estat_isoc_ci_ifp_iu.tsv    (internet use, 2015+)
          raw/estat_isoc_sk_dskl_i21.tsv  (digital skills, 2021/2023/2025)
Έξοδος  : clean/eurostat_digital_clean.csv (tidy/long, UTF-8, χωρίς index)

Αντικαθιστά το 02_clean_internet_use.py ως πηγή του clean αρχείου: ίδια
λογική, γενικευμένη σε συνάρτηση ώστε να μην υπάρχει διπλός κώδικας.
Βασικό μάθημα που εφαρμόζεται: η σειρά των διαστάσεων στην 1η στήλη
ΔΙΑΦΕΡΕΙ ανά dataset, οπότε διαβάζεται από το header — δεν υποτίθεται.

Αποφάσεις (notes.md, 2026-07-05): unit=PC_IND, ind_type=IND_TOTAL,
EU-27 + EU27_2020, έτη 2015+, flags σε στήλη `flag`, ":" -> NaN (κρατιούνται).
"""

from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEAN_FILE = PROJECT_ROOT / "clean" / "eurostat_digital_clean.csv"

MIN_YEAR = 2015
UNIT_LABEL = "% of individuals"

# EU-27 (σύνθεση μετά το Brexit) + επίσημο aggregate. Ελλάδα = EL κατά Eurostat.
COUNTRY_NAMES = {
    "AT": "Austria", "BE": "Belgium", "BG": "Bulgaria", "HR": "Croatia",
    "CY": "Cyprus", "CZ": "Czechia", "DK": "Denmark", "EE": "Estonia",
    "FI": "Finland", "FR": "France", "DE": "Germany", "EL": "Greece",
    "HU": "Hungary", "IE": "Ireland", "IT": "Italy", "LV": "Latvia",
    "LT": "Lithuania", "LU": "Luxembourg", "MT": "Malta",
    "NL": "Netherlands", "PL": "Poland", "PT": "Portugal", "RO": "Romania",
    "SK": "Slovakia", "SI": "Slovenia", "ES": "Spain", "SE": "Sweden",
    "EU27_2020": "European Union (27 countries)",
}

# Ρυθμίσεις ανά dataset: αρχείο + ποιοι δείκτες κρατιούνται (κωδικός -> ετικέτα).
DATASETS = [
    {
        "file": "estat_isoc_ci_ifp_iu.tsv",
        "indicators": {
            "I_IU3": "Internet use in the last 3 months",
            "I_IUEVR": "Ever used the internet",
        },
    },
    {
        "file": "estat_isoc_sk_dskl_i21.tsv",
        "indicators": {
            "I_DSK2_BAB": "At least basic digital skills",
            "I_DSK2_N": "No digital skills",
        },
    },
]


def clean_eurostat_tsv(filename: str, indicators: dict[str, str]) -> pd.DataFrame:
    """Διαβάζει ένα Eurostat full-dataset TSV και επιστρέφει tidy DataFrame
    με τις στήλες του τελικού schema, φιλτραρισμένο στις αποφάσεις μας."""
    path = PROJECT_ROOT / "raw" / filename
    df = pd.read_csv(path, sep="\t", dtype=str)
    df.columns = [c.strip() for c in df.columns]  # trailing spaces στα headers

    # Ονόματα διαστάσεων από το ίδιο το header (π.χ. "freq,ind_type,...\TIME_PERIOD")
    dim_col = df.columns[0]
    dim_names = dim_col.split("\\")[0].split(",")
    df[dim_names] = df[dim_col].str.split(",", expand=True)
    df = df.drop(columns=[dim_col])

    # Φιλτράρισμα στις αποφάσεις μας — πριν το melt, όσο οι γραμμές είναι λίγες
    df = df[
        df["indic_is"].isin(indicators)
        & (df["unit"] == "PC_IND")
        & (df["ind_type"] == "IND_TOTAL")
        & df["geo"].isin(COUNTRY_NAMES)
    ]

    # Wide -> long: κάθε στήλη έτους γίνεται γραμμή
    year_cols = [c for c in df.columns if c.isdigit()]
    long = df.melt(
        id_vars=["indic_is", "geo"], value_vars=year_cols,
        var_name="year", value_name="raw_value",
    )
    long["year"] = long["year"].astype(int)
    long = long[long["year"] >= MIN_YEAR]

    # "85.3 b" -> value=85.3, flag="b" | ": u" -> value=NaN, flag="u"
    parts = long["raw_value"].str.strip().str.extract(
        r"^(?P<num>[\d.]+|:)\s*(?P<flag>.*)$"
    )
    long["value"] = pd.to_numeric(parts["num"].replace(":", None))
    long["flag"] = parts["flag"].str.strip().replace("", None)

    return pd.DataFrame({
        "country_code": long["geo"],
        "country_name": long["geo"].map(COUNTRY_NAMES),
        "year": long["year"],
        "indicator": long["indic_is"].map(indicators),
        "unit": UNIT_LABEL,
        "value": long["value"],
        "flag": long["flag"],
    })


# ---------------------------------------------------------------------------
# Καθαρισμός κάθε dataset και ένωση σε ένα DataFrame
# ---------------------------------------------------------------------------
frames = []
for ds in DATASETS:
    part = clean_eurostat_tsv(ds["file"], ds["indicators"])
    print(f"{ds['file']}: {len(part):,} γραμμές, "
          f"έτη {part['year'].min()}-{part['year'].max()}, "
          f"missing {part['value'].isna().sum()}")
    frames.append(part)

clean = pd.concat(frames, ignore_index=True).sort_values(
    ["indicator", "country_code", "year"], ignore_index=True
)

# ---------------------------------------------------------------------------
# Validation — το script σκάει (assert) αντί να γράψει λάθος αρχείο
# ---------------------------------------------------------------------------
assert clean["country_code"].nunique() == 28, "Περιμέναμε 28 geo (EU-27 + EU27)"
assert clean["indicator"].nunique() == 4, "Περιμέναμε 4 δείκτες"
assert not clean.duplicated(["country_code", "year", "indicator"]).any(), \
    "Διπλότυπα κλειδιά (χώρα, έτος, δείκτης)!"
assert clean["value"].dropna().between(0, 100).all(), "Τιμές εκτός 0-100"
assert clean["country_name"].notna().all(), "Χώρα χωρίς όνομα στο mapping"

# Έλεγχος λογικής συνέπειας μεταξύ δεικτών (όπου υπάρχουν και οι δύο τιμές):
# "τελευταίο 3μηνο" δεν μπορεί να ξεπερνά το "ποτέ" για ίδια χώρα/έτος.
wide_check = clean.pivot_table(
    index=["country_code", "year"], columns="indicator", values="value"
)
both = wide_check.dropna(
    subset=["Internet use in the last 3 months", "Ever used the internet"]
)
assert (both["Internet use in the last 3 months"]
        <= both["Ever used the internet"] + 0.01).all(), \
    "Χρήση 3μήνου > 'ποτέ' — λογικό σφάλμα στα δεδομένα!"

print(f"\nValidation OK: {len(clean):,} γραμμές συνολικά, "
      f"{clean['indicator'].nunique()} δείκτες, "
      f"{clean['value'].isna().sum()} missing")
print(clean.groupby("indicator").size().to_string())

clean.to_csv(CLEAN_FILE, index=False, encoding="utf-8")
print(f"\nΓράφτηκε: {CLEAN_FILE}")

print("\n--- ΔΕΙΓΜΑ: 5 γραμμές digital skills ---")
print(clean[clean["indicator"] == "At least basic digital skills"]
      .head(5).to_string(index=False))
