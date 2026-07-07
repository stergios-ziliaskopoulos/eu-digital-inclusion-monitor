# -*- coding: utf-8 -*-
"""
02_clean_internet_use.py — Καθαρισμός του Eurostat isoc_ci_ifp_iu TSV.

Είσοδος : raw/estat_isoc_ci_ifp_iu.tsv   (δεν τροποποιείται ΠΟΤΕ)
Έξοδος  : clean/eurostat_digital_clean.csv (tidy/long, UTF-8, χωρίς index)

Αποφάσεις (βλ. notes.md, 2026-07-05):
  - Δείκτες: I_IU3 (χρήση internet τελευταίο 3μηνο) + I_IUEVR (ποτέ χρήση)
  - unit: μόνο PC_IND (% όλων των ατόμων) — ο άλλος έχει άλλον παρονομαστή
  - ind_type: μόνο IND_TOTAL (όλα τα άτομα 16-74)
  - geo: EU-27 χώρες + EU27_2020 aggregate
  - Έτη: 2015 και μετά
  - Flags: αφαιρούνται από το value, κρατιούνται σε στήλη `flag`
  - Missing (":") → NaN, οι γραμμές ΚΡΑΤΙΟΥΝΤΑΙ (το Qlik χειρίζεται nulls)
"""

from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_FILE = PROJECT_ROOT / "raw" / "estat_isoc_ci_ifp_iu.tsv"
CLEAN_FILE = PROJECT_ROOT / "clean" / "eurostat_digital_clean.csv"

# ---------------------------------------------------------------------------
# Παράμετροι φιλτραρίσματος
# ---------------------------------------------------------------------------

# Κωδικοί Eurostat -> ευανάγνωστες ετικέτες για το Qlik (legends, φίλτρα)
INDICATORS = {
    "I_IU3": "Internet use in the last 3 months",
    "I_IUEVR": "Ever used the internet",
}

UNIT_CODE = "PC_IND"          # % of individuals
UNIT_LABEL = "% of individuals"
IND_TYPE = "IND_TOTAL"        # όλα τα άτομα 16-74
MIN_YEAR = 2015

# EU-27 (σύνθεση μετά το Brexit) + το επίσημο aggregate.
# Προσοχή στους "eurostat-ισμούς": Ελλάδα = EL (όχι GR).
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

# ---------------------------------------------------------------------------
# 1. Φόρτωση raw — όλα ως text, και strip στα headers (έχουν trailing spaces)
# ---------------------------------------------------------------------------
df = pd.read_csv(RAW_FILE, sep="\t", dtype=str)
df.columns = [c.strip() for c in df.columns]
dim_col = df.columns[0]

print(f"Raw: {len(df):,} γραμμές")
print("\n--- ΔΕΙΓΜΑ ΠΡΙΝ (5 γραμμές, πρώτες 4 στήλες ετών) ---")
print(df.iloc[:5, :5].to_string(index=False))

# ---------------------------------------------------------------------------
# 2. Σπάσιμο της στήλης διαστάσεων στα 5 πεδία της
# ---------------------------------------------------------------------------
df[["freq", "indic_is", "unit", "ind_type", "geo"]] = (
    df[dim_col].str.split(",", expand=True)
)
df = df.drop(columns=[dim_col])

# ---------------------------------------------------------------------------
# 3. Φιλτράρισμα διαστάσεων ΠΡΙΝ το melt — δουλεύουμε με 56 γραμμές αντί 49.519,
#    οπότε ό,τι ακολουθεί είναι φθηνό και εύκολο να ελεγχθεί.
# ---------------------------------------------------------------------------
df = df[
    df["indic_is"].isin(INDICATORS)
    & (df["unit"] == UNIT_CODE)
    & (df["ind_type"] == IND_TYPE)
    & df["geo"].isin(COUNTRY_NAMES)
]
print(f"\nΜετά το φιλτράρισμα διαστάσεων: {len(df)} γραμμές "
      f"(αναμένονται {len(INDICATORS) * len(COUNTRY_NAMES)} = "
      f"2 δείκτες × 28 geo)")

# ---------------------------------------------------------------------------
# 4. Melt: wide -> long. Κάθε στήλη έτους γίνεται γραμμή (year, value).
# ---------------------------------------------------------------------------
year_cols = [c for c in df.columns if c.isdigit()]
long = df.melt(
    id_vars=["indic_is", "unit", "geo"],
    value_vars=year_cols,
    var_name="year",
    value_name="raw_value",
)
long["year"] = long["year"].astype(int)

# ---------------------------------------------------------------------------
# 5. Φίλτρο έτους (2015+)
# ---------------------------------------------------------------------------
long = long[long["year"] >= MIN_YEAR]

# ---------------------------------------------------------------------------
# 6. Καθαρισμός τιμών: "85.3 b" -> value=85.3, flag="b"
#                      ": u"    -> value=NaN,  flag="u"
#    Το regex πιάνει προαιρετικό αριθμό στην αρχή και προαιρετικά γράμματα μετά.
# ---------------------------------------------------------------------------
parts = long["raw_value"].str.strip().str.extract(
    r"^(?P<num>[\d.]+|:)\s*(?P<flag>.*)$"
)
long["value"] = pd.to_numeric(parts["num"].replace(":", None))
long["flag"] = parts["flag"].str.strip().replace("", None)

# ---------------------------------------------------------------------------
# 7. Τελικές στήλες: κωδικοί -> ονόματα, σειρά κατά το spec, ταξινόμηση
# ---------------------------------------------------------------------------
clean = pd.DataFrame({
    "country_code": long["geo"],
    "country_name": long["geo"].map(COUNTRY_NAMES),
    "year": long["year"],
    "indicator": long["indic_is"].map(INDICATORS),
    "unit": UNIT_LABEL,
    "value": long["value"],
    "flag": long["flag"],
}).sort_values(["indicator", "country_code", "year"], ignore_index=True)

# ---------------------------------------------------------------------------
# 8. Validation — αν κάτι δεν ισχύει, το script σταματά με σφάλμα (assert),
#    ώστε να μη βγει ποτέ "σιωπηλά" λάθος αρχείο.
# ---------------------------------------------------------------------------
assert clean["country_code"].nunique() == 28, "Περιμέναμε 28 geo (EU-27 + EU27)"
assert not clean.duplicated(["country_code", "year", "indicator"]).any(), \
    "Διπλότυπα κλειδιά (χώρα, έτος, δείκτης)!"
assert clean["year"].between(MIN_YEAR, 2025).all(), "Έτος εκτός εύρους"
valid = clean["value"].dropna()
assert valid.between(0, 100).all(), "Τιμές εκτός 0-100 (είναι ποσοστά!)"
assert clean["country_name"].notna().all(), "Χώρα χωρίς όνομα στο mapping"

n_missing = clean["value"].isna().sum()
print(f"\nValidation OK: {len(clean):,} γραμμές, 28 geo, "
      f"{clean['year'].min()}-{clean['year'].max()}, "
      f"{n_missing} missing values ({n_missing / len(clean):.1%})")
print("Flags στο clean αρχείο:")
print(clean["flag"].value_counts(dropna=False).to_string())

# ---------------------------------------------------------------------------
# 9. Εξαγωγή: UTF-8, χωρίς index
# ---------------------------------------------------------------------------
clean.to_csv(CLEAN_FILE, index=False, encoding="utf-8")
print(f"\nΓράφτηκε: {CLEAN_FILE}")

print("\n--- ΔΕΙΓΜΑ ΜΕΤΑ (5 γραμμές) ---")
print(clean.head(5).to_string(index=False))
