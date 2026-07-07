# EU Digital Economy — Qlik Sense Portfolio Project

## Σκοπός
Qlik Sense app με δείκτες ψηφιακής οικονομίας της ΕΕ (Eurostat: internet use /
digital skills, ανά χώρα και έτος). Το data preparation γίνεται εδώ (Python),
το Qlik app χτίζεται στο Qlik Cloud.

## Δομή project
```
eu-data-project/
├── raw/        Αρχεία όπως κατέβηκαν από Eurostat — ΔΕΝ τροποποιούνται ποτέ
├── clean/      Καθαρισμένα CSV, έτοιμα για φόρτωση στο Qlik
├── scripts/    Python scripts καθαρισμού/validation, με σχόλια
└── notes.md    Αυτό το αρχείο — τι κάναμε, γιατί, πότε
```

## Πηγή δεδομένων
- Eurostat Data Browser (https://ec.europa.eu/eurostat/databrowser/)
- Υποψήφια datasets:
  - `isoc_ci_ifp_iu` — Individuals: internet use
  - `isoc_sk_dskl_i21` — Individuals' level of digital skills (από 2021, μεθοδολογία DSK2)
- Λήψη: χειροκίνητα από τον browser (fallback: Eurostat API)

## Προδιαγραφές clean αρχείου (`clean/eurostat_digital_clean.csv`)
| Στήλη        | Περιγραφή                                      |
|--------------|------------------------------------------------|
| country_code | Κωδικός χώρας (ISO/Eurostat geo code)          |
| country_name | Πλήρες όνομα χώρας                             |
| year         | Έτος (2015+)                                   |
| indicator    | Κωδικός/όνομα δείκτη                           |
| unit         | Μονάδα μέτρησης (π.χ. % ατόμων)                |
| value        | Καθαρή αριθμητική τιμή (flags αφαιρεμένα, ":" → NaN) |

Κανόνες: μόνο EU-27 + EU27 aggregate (ξεχωριστές γραμμές), tidy/long format,
UTF-8, χωρίς index στήλη.

## Ημερολόγιο εργασιών

### 2026-07-06 — Αναβάθμιση σε "European Digital Inclusion Monitor"
- Νέο framing: το app απαντά «ποιες χώρες κινδυνεύουν να μείνουν πίσω στην
  ψηφιακή ένταξη;» — όχι απλή απεικόνιση δεικτών.
- `scripts/05_enrich_dataset.py` → `clean/digital_inclusion_enriched.csv`
  (784 γραμμές, +9 αναλυτικές στήλες: eu_average, gap_from_eu, yoy_change,
  years_span, total_change, rank_in_year, quartile_in_year,
  improvement_vs_eu, inclusion_flag).
- Νέες αποφάσεις (εγκρίθηκαν): (α) eu_average = επίσημο EU27_2020 aggregate
  (σταθμισμένο· συνέπεια με επίσημα EU dashboards), (β) direction-aware
  χειρισμός του "No digital skills" (rank 1 = χαμηλότερη τιμή, flag
  αντεστραμμένο), (γ) yoy_change από την προηγούμενη ΔΙΑΘΕΣΙΜΗ παρατήρηση
  + στήλη years_span (διετή skills, Γαλλία 2020), (δ) παράθυρο βελτίωσης
  για το inclusion_flag = όλη η περίοδος (σταθερότητα έναντι θορύβου).
- EU27_2020 γραμμές: χωρίς gap/rank/quartile/flag (δεν είναι χώρα).
- Validation: αγκύρωση σε γνωστή τιμή (Ελλάδα 2023 gap −6.43), έλεγχος
  πολικότητας (Ρουμανία rank 27 στο No digital skills), flags μόνο στο
  τελευταίο έτος. Spot-checks EL/DK/RO — λογικά αποτελέσματα.
- Νέα docs: `docs/methodology.md` (ορισμοί, τύποι, limitations, δήλωση
  «illustrative flag»), `docs/insights_draft.md` (8 επαληθευμένα ευρήματα).
- Headline εύρημα: το spread πρόσβασης έκλεισε 41.6→13.9 pp (2015→2025),
  το spread δεξιοτήτων ΔΕΝ κλείνει (51.4→51.8 pp, 2021→2025).

### 2026-07-05 — Εκκίνηση project
- Δημιουργήθηκε η δομή φακέλων (raw/, clean/, scripts/) και το notes.md.
- Επόμενο βήμα: τοποθέτηση raw CSV από Eurostat στο raw/ → εξερεύνηση δομής
  (format, flags, missing values) → σχέδιο καθαρισμού → έγκριση → script.

### 2026-07-05 — Παραλαβή raw αρχείου
- `raw/estat_isoc_ci_ifp_iu.tsv` (6.9 MB, 49.519 γραμμές δεδομένων + header).
- Μορφή: Eurostat full-dataset TSV (SDMX). Πρώτη στήλη = 5 διαστάσεις
  ενωμένες με κόμμα (`freq,indic_is,unit,ind_type,geo`), μετά μία στήλη ανά
  έτος 2002–2025 (wide format). Missing = `:`, flags κολλημένα στις τιμές
  (π.χ. `: u`, `85.3 b`).
- Επόμενο βήμα: πλήρης εξερεύνηση (τιμές διαστάσεων, flags, κάλυψη ετών/χωρών)
  πριν από οποιονδήποτε καθαρισμό.

## Data dictionary (raw αρχείου)
Πηγή: `scripts/01_explore_raw.py` (2026-07-05). 49.519 γραμμές × 25 στήλες.

**Διαστάσεις** (1η στήλη, χωρισμένες με κόμμα):
- `freq`: πάντα `A` (Annual) — καμία πληροφορία, θα αγνοηθεί.
- `indic_is` (7 τιμές): ο δείκτης. Κυριότεροι: `I_IU3` (χρήση internet τους
  τελευταίους 3 μήνες — ο "headline" δείκτης), `I_IUEVR` (έχει χρησιμοποιήσει
  ποτέ), `I_ILT12`/`I_IMT12`/`I_IUMT12`/`I_I3_12`/`I_IUX` (παραλλαγές
  τελευταίας χρήσης / μη-χρήστες).
- `unit` (2 τιμές): `PC_IND` (% όλων των ατόμων), `PC_IND_ILT12` (% ατόμων
  που χρησιμοποίησαν internet τους τελευταίους 12 μήνες — άλλος παρονομαστής!).
- `ind_type` (182 τιμές): κατηγορία πληθυσμού (σύνολο `IND_TOTAL`, φύλο+ηλικία
  `F_/M_Y...`, ηλικιακές ομάδες `Y16_24` κ.λπ., εκπαίδευση, εισόδημα...).
- `geo` (44 τιμές): EU-27 χώρες + υποψήφιες/ΕΖΕΣ (AL, BA, CH, IS, ME, MK, NO,
  RS, TR, UK, XK) + aggregates (EA, EU15, EU25, EU27_2007, EU27_2020, EU28).
  Προσοχή: Ελλάδα = `EL` (όχι GR).

**Στήλες ετών**: 2002–2025, wide format. Τα headers έχουν trailing spaces
("2002 ") — θέλουν strip.

**Τιμές**: text. Missing = ":" (55,4% όλων των κελιών!). Flags μετά την τιμή:
`u` = low reliability (49.242), `b` = break in time series (8.199),
`e` = estimated (1.671), `bu` = συνδυασμός (570), `: @C` = missing/confidential
(24, μόνο DE). Κάλυψη ανά έτος: σχεδόν μηδενική το 2002, >50% από το 2012.

### 2026-07-05 — Digital skills dataset (isoc_sk_dskl_i21)
- Λήψη μέσω Eurostat SDMX API (`scripts/03_download_digital_skills.py`) →
  `raw/estat_isoc_sk_dskl_i21.tsv` (11,8 MB, 226.728 γραμμές). Το script
  αρνείται overwrite υπάρχοντος raw αρχείου.
- **Μάθημα**: η σειρά διαστάσεων στο header ΔΙΑΦΕΡΕΙ ανά dataset
  (`freq,ind_type,indic_is,unit,geo` εδώ, ενώ `freq,indic_is,unit,ind_type,geo`
  στο isoc_ci_ifp_iu). Το 01_explore_raw.py διορθώθηκε να διαβάζει τα ονόματα
  από το header αντί να τα υποθέτει, και δέχεται πλέον όρισμα αρχείου.

### 2026-07-06 — Qlik build: Sheets 1-2 ολοκληρώθηκαν
- App: "European Digital Inclusion Monitor" (Qlik Cloud, space: EU digital
  economy data project), δεδομένα: digital_inclusion_enriched.csv (UTF-8).
- Sheet 1 Executive Overview: KPIs (set analysis), χάρτης με χρώμα ανά
  inclusion_flag, text legend + disclaimer. Sheet 2 Country Comparison:
  bar chart με quartile colors + EU27 reference line, ranking table.
- Θωράκιση: calculation condition `Count(distinct indicator)=1` σε όλα τα
  αναλυτικά charts (στον χάρτη: layer Show condition — δεν έχει calc cond.).
- Gotcha που λύθηκε: τα κενά κελιά CSV φορτώνονται στο Qlik ως κενά strings
  (όχι nulls) → το only(inclusion_flag) αποτυγχάνει· λύση: maxstring με set
  analysis στο year. Επίσης: calculated dimensions θέλουν αρχικό «=».
- Εκκρεμούν: Sheets 3 (Trends), 4 (Inclusion Status scatter), 5 (Insights),
  QA pass, publish, README.

### 2026-07-07 — Sheets 3-5 + QA pass
- Sheet 3 Trends: line chart (Avg αντί Sum ώστε το κενό Γαλλίας 2020 να
  εμφανίζεται ως διακοπή, όχι ως 0), γραμμή-στόχος 80% (Show condition με
  GetFieldSelections), momentum bar με direction-aware χρώματα.
- Sheet 4 Inclusion Status: scatter gap×improvement με reference lines 0/0
  (τεταρτημόρια = ο ορισμός του flag), πίνακας At risk, σημείωση για την
  αντιστροφή τεταρτημορίων στο No digital skills.
- Sheet 5 Key Insights: 9 ευρήματα σε 3 ενότητες + About box με πηγή,
  pipeline και υπογραφή.
- QA pass: break-tests OK (0 και 2+ δείκτες → μηνύματα παντού), 1 δεκαδικό
  σε όλες τις measures (Rank/counts ακέραιοι), Include nulls off, Totals off.
- Qlik bugs που πιάστηκαν στην πορεία: Sum(τίποτα)=0 (βουτιά Γαλλίας, φούσκα
  «−» στο (0,0) του scatter), polarity-blind χρώμα στο momentum bar,
  Show condition vs Expression σε reference lines.
- Εκκρεμή: 3 κοσμητικά (labels reference lines, κενά σε text) + publish + README.

## Data dictionary — isoc_sk_dskl_i21 (digital skills)
- `freq`: πάντα A.
- `ind_type` (139): κατηγορίες πληθυσμού, όπως στο πρώτο dataset (IND_TOTAL κ.λπ.).
- `indic_is` (24): δείκτες δεξιοτήτων DigComp 2.0 (μεθοδολογία DSK2):
  `I_DSK2_BAB` = τουλάχιστον βασικές (headline, στόχος Digital Decade),
  `I_DSK2_B` = βασικές, `I_DSK2_AB` = πάνω από βασικές, `I_DSK2_N` = καμία,
  `I_DSK2_LM/LW` = περιορισμένες, `I_DSK2_X/NA` = μη αξιολογήσιμες, και ανά
  τομέα: CC (επικοινωνία), DCC (δημιουργία περιεχομένου), IL (πληροφοριακός
  γραμματισμός), PS (επίλυση προβλημάτων), SF (ασφάλεια).
- `unit` (2): PC_IND (% όλων) / PC_IND_IU3 (% χρηστών internet 3μήνου —
  άλλος παρονομαστής, όπως και στο πρώτο dataset).
- `geo` (39): EU-27 + EU27_2020 + υποψήφιες/ΕΖΕΣ. Χωρίς UK/EU28 (νεότερο dataset).
- **Έτη: μόνο 2021, 2023, 2025** — η έρευνα είναι διετής και η μεθοδολογία
  DSK2 ξεκίνησε το 2021. Το φίλτρο "2015+" ικανοποιείται αυτόματα.
- Missing 14,5%. Flags: u (59.028 — μικρές υποομάδες), b (750), bu (48).

## Αποφάσεις καθαρισμού (2026-07-05)
1. **Δείκτες**: I_IU3 + I_IUEVR — headline δείκτης + συμπληρωματικός· οι 5
   παραλλαγές μη-χρήσης εκτός για απλότητα. Στο clean αρχείο ως ευανάγνωστες
   ετικέτες ("Internet use in the last 3 months", "Ever used the internet"),
   γιατί η στήλη indicator εμφανίζεται αυτούσια σε Qlik legends/φίλτρα.
2. **unit**: μόνο PC_IND (% όλων των ατόμων). Το PC_IND_ILT12 έχει διαφορετικό
   παρονομαστή — μη συγκρίσιμα ποσοστά, δεν αναμιγνύονται.
3. **ind_type**: μόνο IND_TOTAL (όλα τα άτομα 16-74). Τα demographics
   breakdowns μένουν για μελλοντική έκδοση (θα απαιτούσαν στήλη population_group).
4. **geo**: EU-27 + EU27_2020 aggregate (η σύνθεση μετά το Brexit — όχι EU28
   κ.λπ.). Ελλάδα = EL κατά Eurostat.
5. **Flags**: αφαιρούνται από το value, κρατιούνται σε ξεχωριστή στήλη `flag`
   (+1 στήλη στο αρχικό spec) — data-quality πληροφορία για το dashboard.
6. **Missing (":")**: γίνονται NaN και οι γραμμές ΚΡΑΤΙΟΥΝΤΑΙ, ώστε τα κενά
   να είναι ορατά στο Qlik (πλήρες πλέγμα χώρα × έτος × δείκτης).

7. **Digital skills δείκτες**: I_DSK2_BAB ("At least basic digital skills" —
   ο headline του στόχου Digital Decade 80%/2030) + I_DSK2_N ("No digital
   skills" — ψηφιακός αποκλεισμός). Τα υπόλοιπα 22 (επίπεδα/τομείς) εκτός.
8. **Ενιαίο clean αρχείο** και για τα δύο datasets: ίδιο schema, η στήλη
   indicator τα ξεχωρίζει· ένα load στο Qlik, εύκολα συνδυαστικά charts.

### Αποτέλεσμα (`clean/eurostat_digital_clean.csv`)
- **784 γραμμές, 4 δείκτες** (UTF-8, χωρίς index):
  - Internet use (I_IU3, I_IUEVR): 2×308 = 616 γραμμές, 2015-2025 (11 έτη × 28 geo)
  - Digital skills (I_DSK2_BAB, I_DSK2_N): 2×84 = 168 γραμμές, 2021/2023/2025
- Στήλες: country_code, country_name, year, indicator, unit, value, flag.
- Validation (asserts στο script): 28 geo, 4 δείκτες, χωρίς διπλότυπα κλειδιά,
  τιμές 0-100, πλήρες mapping ονομάτων, ΚΑΙ cross-indicator έλεγχος:
  «χρήση 3μήνου ≤ έχει χρησιμοποιήσει ποτέ» ανά χώρα/έτος.
- Missing: μόνο 2 (Γαλλία 2020, COVID — η έρευνα δεν διεξήχθη).

### 2026-07-05 — Καθαρισμός ολοκληρώθηκε (και τα δύο datasets)
- `scripts/01_explore_raw.py`: εξερεύνηση δομής, παίρνει αρχείο ως όρισμα.
- `scripts/02_clean_internet_use.py`: v1 καθαρισμού (μόνο internet use) —
  ΞΕΠΕΡΑΣΜΕΝΟ, κρατιέται ως ιστορικό.
- `scripts/03_download_digital_skills.py`: λήψη isoc_sk_dskl_i21 μέσω API.
- `scripts/04_build_clean_dataset.py`: **η πηγή του clean αρχείου** — γενική
  συνάρτηση καθαρισμού, καλείται ανά dataset, ενιαίο output + validation.
- Πρακτικό μάθημα: το write απέτυχε με PermissionError όσο το CSV ήταν
  ανοιχτό στο Excel (Windows file lock) — κλείνουμε το Excel πριν από refresh.
- Επόμενο βήμα: φόρτωση του clean CSV στο Qlik Cloud από τον Στέργιο.
