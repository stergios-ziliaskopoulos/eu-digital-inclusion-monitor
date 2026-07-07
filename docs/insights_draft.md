# Insights draft — European Digital Inclusion Monitor

Verified findings from `clean/digital_inclusion_enriched.csv` (computed
2026-07-06, script `05_enrich_dataset.py`). Each bullet is a candidate story
for the Insights sheet in Qlik. Figures are percentage points (pp) unless
stated otherwise.

1. **Access is converging — skills are not.** The spread between the best and
   worst EU country in internet use collapsed from **41.6 pp in 2015 to
   13.9 pp in 2025**; the spread in basic digital skills barely moved
   (**51.4 pp in 2021 → 51.8 pp in 2025**). The digital divide has shifted
   from *connection* to *competence*.

2. **The Digital Decade 80 % skills target looks out of reach on current
   trends.** The EU27 average stands at **60.4 %** in 2025 — it gained just
   +6.5 pp in four years, but needs another **+19.6 pp by 2030**. Only four
   countries are already above the target: **NL (83.6), IE (82.8), DK (81.5),
   FI (81.0)**.

3. **Eight countries are "At risk" on basic digital skills in 2025** (below
   the EU average and falling further behind): **RO, SI, LV, EL, SK, LT, CY,
   PT**. Five of them — **SI (−3.2), LV (−2.4), SK (−1.6), EL (−1.5),
   LU (−1.4)** — actually have *lower* skills in 2025 than in 2021, while the
   EU average rose +6.5.

4. **The Romania paradox: connectivity without competence.** Romania posted
   the EU's largest internet-use gain (+37.4 pp, from 55.8 % to 93.2 %) and is
   now within 0.6 pp of the EU average — yet it remains **last in basic
   skills (31.8 %, gap −28.6)** and has the EU's highest share of people with
   **no digital skills at all (19.7 % vs EU 9.0 %)**. Access alone does not
   create inclusion.

5. **Greece: two speeds in one country.** In internet use Greece is a
   textbook *catching-up* case — the gap to the EU narrowed from −10.9 (2015)
   to −4.6 (2025), improving **6.3 pp faster than the EU**. But in basic
   skills Greece went backwards (52.5 % → 51.0 %) while the EU advanced, so
   the skills gap widened more than sixfold, from **−1.4 to −9.4** → flagged
   **At risk**.

6. **A persistent southern/eastern access gap has almost closed.** Eight
   countries (BG, EL, HR, IT, LT, PL, PT, RO) stayed below the EU internet-use
   average in *every single year* 2015–2025 — yet by 2025 all but one are
   "Catching up", and the worst performer (Bulgaria) is at 86.9 %, a level the
   EU average itself only reached in 2020.

7. **Slovakia is the quiet warning.** It is the *only* country flagged
   At-risk on internet use in 2025 (92.5 %, just −1.3 below the EU) — not
   because it is low, but because it is the only laggard improving *more
   slowly* than the EU. Combined with declining skills (−1.6 since 2021,
   flagged At risk there too), it is drifting rather than catching up.

8. **Leaders have hit the ceiling.** Denmark and the Netherlands both sit at
   **99.7 %** internet use in 2025 (Denmark's `improvement_vs_eu` is −12.7 —
   a pure ceiling effect, see methodology limitation #2). For the top
   quartile, the story — and any policy attention — is entirely in skills,
   where Denmark jumped **+11.8 pp between 2023 and 2025** to 81.5 %.

9. **Greece's problem is low skills, not no skills.** Its share of people
   with *no* digital skills is near the EU average (**9.2 % vs 9.0 %**,
   rank 14) — but it ranks **22nd on basic skills (51.0 %)**. Many Greeks
   are online with *some* skills; too few reach the basic threshold.
   A cross-indicator finding: visible only by combining `I_DSK2_BAB` and
   `I_DSK2_N`. Policy implication: upskilling, not first access.
   *(Added 2026-07-07 during dashboard build.)*

---
*Base note for all bullets: survey estimates; changes of ±1–2 pp are within
sampling noise (methodology limitation #1). The inclusion flags are the
illustrative composite defined in `methodology.md`, not an official measure.*
