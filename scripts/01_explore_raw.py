# -*- coding: utf-8 -*-
"""
01_explore_raw.py — Εξερεύνηση του raw Eurostat TSV (isoc_ci_ifp_iu).

Σκοπός: να καταλάβουμε τη δομή του αρχείου ΠΡΙΝ αποφασίσουμε βήματα
καθαρισμού. Δεν γράφει τίποτα στο δίσκο — μόνο διαβάζει και τυπώνει.

Μορφή αρχείου (Eurostat "full dataset" TSV):
  - Διαχωριστικό στηλών: TAB
  - Η 1η στήλη περιέχει 5 διαστάσεις ενωμένες με ΚΟΜΜΑ:
      freq,indic_is,unit,ind_type,geo
  - Οι υπόλοιπες στήλες: ένα έτος η καθεμία (2002..2025) — wide format
  - Missing value: ":"   Flags: γράμματα μετά την τιμή (π.χ. "85.3 b", ": u")
"""

import sys
from pathlib import Path

import pandas as pd

# Δουλεύουμε με paths σχετικά με τη ρίζα του project, ώστε το script
# να τρέχει από οπουδήποτε.
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Το αρχείο δίνεται ως όρισμα (python 01_explore_raw.py estat_XXX.tsv).
# Χωρίς όρισμα, εξερευνά το πρώτο μας dataset — ίδια συμπεριφορά όπως πριν.
filename = sys.argv[1] if len(sys.argv) > 1 else "estat_isoc_ci_ifp_iu.tsv"
RAW_FILE = PROJECT_ROOT / "raw" / filename
print(f"Εξερεύνηση: {RAW_FILE.name}\n")

# ---------------------------------------------------------------------------
# 1. Φόρτωση: όλα ως text (dtype=str), για να δούμε τα δεδομένα ΟΠΩΣ είναι,
#    χωρίς το pandas να "μαντέψει" τύπους και να κρύψει προβλήματα.
# ---------------------------------------------------------------------------
df = pd.read_csv(RAW_FILE, sep="\t", dtype=str)

print("=" * 70)
print("1. ΓΕΝΙΚΗ ΕΙΚΟΝΑ")
print("=" * 70)
print(f"Γραμμές: {len(df):,}   Στήλες: {len(df.columns)}")
print(f"Ονόματα στηλών: {list(df.columns)}")

# ---------------------------------------------------------------------------
# 2. Σπάσιμο της 1ης στήλης στις 5 διαστάσεις (μόνο για την εξερεύνηση —
#    ο κανονικός μετασχηματισμός θα γίνει στο script καθαρισμού).
# ---------------------------------------------------------------------------
dim_col = df.columns[0]  # π.χ. 'freq,indic_is,unit,ind_type,geo\TIME_PERIOD'
dims = df[dim_col].str.split(",", expand=True)

# ΠΡΟΣΟΧΗ: η σειρά των διαστάσεων ΔΙΑΦΕΡΕΙ ανά dataset (το μάθαμε με το
# isoc_sk_dskl_i21!). Γι' αυτό διαβάζουμε τα ονόματα από το ίδιο το header
# αντί να τα hardcode-άρουμε: "freq,ind_type,...,geo\TIME_PERIOD" -> λίστα.
dims.columns = dim_col.split("\\")[0].split(",")

print()
print("=" * 70)
print("2. ΔΙΑΣΤΑΣΕΙΣ — μοναδικές τιμές")
print("=" * 70)
for col in dims.columns:
    values = sorted(dims[col].unique())
    print(f"\n{col} ({len(values)} τιμές):")
    print(f"  {values}")

# ---------------------------------------------------------------------------
# 3. Στήλες ετών: τα headers έχουν κενά στο τέλος (π.χ. "2002 ") — συχνή
#    "παγίδα" στα Eurostat TSV. Το ελέγχουμε ρητά.
# ---------------------------------------------------------------------------
year_cols = [c for c in df.columns if c != dim_col]
has_spaces = any(c != c.strip() for c in year_cols)
print()
print("=" * 70)
print("3. ΣΤΗΛΕΣ ΕΤΩΝ")
print("=" * 70)
print(f"Εύρος: {year_cols[0].strip()} έως {year_cols[-1].strip()} "
      f"({len(year_cols)} στήλες)")
print(f"Κενά (spaces) μέσα στα ονόματα headers: {'ΝΑΙ' if has_spaces else 'όχι'}")

# ---------------------------------------------------------------------------
# 4. Flags: κάθε κελί τιμής είναι "αριθμός" ή ":" προαιρετικά ακολουθούμενα
#    από γράμματα-flags. Μαζεύουμε ό,τι μη-αριθμητικό εμφανίζεται, με συχνότητες.
# ---------------------------------------------------------------------------
print()
print("=" * 70)
print("4. FLAGS ΚΑΙ MISSING VALUES")
print("=" * 70)

# Ενώνουμε όλες τις στήλες ετών σε μία μεγάλη σειρά τιμών (μόνο για μέτρημα).
all_values = df[year_cols].stack()

# Το flag είναι ό,τι μένει αν αφαιρέσουμε ψηφία, τελεία και το ":".
flags = (
    all_values.str.replace(r"[0-9.:]+", "", regex=True)  # πετάμε το αριθμητικό μέρος
    .str.strip()                                          # καθαρίζουμε κενά
    .replace("", "χωρίς flag")
)
print("Συχνότητα flags σε όλα τα κελιά τιμών:")
print(flags.value_counts().to_string())

missing = all_values.str.strip().str.startswith(":").sum()
print(f"\nΚελιά με ':' (missing): {missing:,} από {len(all_values):,} "
      f"({missing / len(all_values):.1%})")

# ---------------------------------------------------------------------------
# 5. Κάλυψη ανά έτος: πόσα κελιά ΕΧΟΥΝ τιμή σε κάθε έτος; Μας δείχνει από
#    πότε το dataset έχει "ουσία" (σχετικό με το φίλτρο 2015+).
# ---------------------------------------------------------------------------
print()
print("=" * 70)
print("5. ΚΑΛΥΨΗ ΑΝΑ ΕΤΟΣ (% κελιών με πραγματική τιμή)")
print("=" * 70)
for col in year_cols:
    non_missing = (~df[col].str.strip().str.startswith(":")).mean()
    bar = "#" * round(non_missing * 40)
    print(f"  {col.strip()}: {non_missing:6.1%} {bar}")

# ---------------------------------------------------------------------------
# 6. Δείγμα 5 γραμμών όπως είναι στο raw (πρώτες 6 στήλες για ευανάγνωστο output)
# ---------------------------------------------------------------------------
print()
print("=" * 70)
print("6. ΔΕΙΓΜΑ 5 ΓΡΑΜΜΩΝ (raw, πρώτες στήλες)")
print("=" * 70)
print(df.iloc[:5, :6].to_string(index=False))
