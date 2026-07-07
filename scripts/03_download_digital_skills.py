# -*- coding: utf-8 -*-
"""
03_download_digital_skills.py — Λήψη του isoc_sk_dskl_i21 από το Eurostat API.

Χρησιμοποιούμε το SDMX 2.1 dissemination API της Eurostat, με format=TSV,
ώστε το αρχείο να έχει ΤΗΝ ΙΔΙΑ μορφή με το isoc_ci_ifp_iu που κατεβάσαμε
χειροκίνητα (διαστάσεις με κόμμα στην 1η στήλη, στήλες ετών, flags).

Γιατί script και όχι browser: αναπαραγωγιμότητα — το URL + η ημερομηνία
λήψης καταγράφονται, και οποιοσδήποτε μπορεί να ξανατρέξει τη λήψη.

Ασφάλεια: ΔΕΝ αντικαθιστά υπάρχον αρχείο στο raw/ (τα raw δεν πειράζονται).
"""

import sys
import urllib.request
from datetime import date
from pathlib import Path

DATASET = "isoc_sk_dskl_i21"  # Individuals' level of digital skills (από 2021)
URL = (
    "https://ec.europa.eu/eurostat/api/dissemination/sdmx/2.1/data/"
    f"{DATASET}?format=TSV"
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUT_FILE = PROJECT_ROOT / "raw" / f"estat_{DATASET}.tsv"

# --- Προστασία: το raw/ είναι append-only, ποτέ overwrite -------------------
if OUT_FILE.exists():
    sys.exit(f"ΣΤΟΠ: το {OUT_FILE.name} υπάρχει ήδη στο raw/ — δεν το πειράζω. "
             "Αν θες νέα λήψη, μετονόμασε/μετακίνησε πρώτα το παλιό συνειδητά.")

# --- Λήψη -------------------------------------------------------------------
print(f"Κατεβάζω: {URL}")
with urllib.request.urlopen(URL, timeout=120) as response:
    data = response.read()

OUT_FILE.write_bytes(data)
size_mb = OUT_FILE.stat().st_size / 1_048_576
print(f"Αποθηκεύτηκε: {OUT_FILE}  ({size_mb:.1f} MB, λήψη {date.today()})")
