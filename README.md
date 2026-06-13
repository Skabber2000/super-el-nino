# Super El Niño: A Global Risk Assessment

**📊 Read the report → https://skabber2000.github.io/super-el-nino/**
*(available in English, Українська, Português, 中文, Español, Français, 日本語, עברית, العربية)*

A probabilistic risk assessment of the next very-strong ("super") El Niño — tracing it
from the equatorial Pacific to Europe, the wider world, the global economy and the
security order. Built entirely on **open, no-credential observing-system data**, a
physics-structured Monte-Carlo simulation, and the peer-reviewed literature.

---

## What's inside

A single self-contained HTML report (15 sections, 18 figures), covering:

1. **What a super El Niño is, and why it matters** — the phenomenon and the past giants
   (1982/83, 1997/98, 2015/16, 2023/24).
2. **Is one coming?** — the current equatorial-Pacific **Warm Water Volume** precursor,
   which leads ENSO by ~6 months (satellite + Argo + mooring data).
3. **Satellite imaging** — the El Niño "tongue" reproduced from NOAA OISST gridded SST.
4. **Europe** — the honest core: a *weak, probabilistic* late-winter NAO tilt, simulated
   as calibrated probabilities (not point forecasts) and verified against climatology.
5. **The rest of the world** — far more robust impacts (drought in eastern Australia &
   southern Africa, flooding in Peru & East Africa, …).
6. **Economy & food security** — commodity-price and multi-trillion-dollar consequences.
7. **Conflict** — a careful, second-order assessment of climate as a threat multiplier,
   including the Russia–Ukraine war and broader escalation risk.

> **Honest framing:** the European winter signal is a probability shift, not a
> prediction; the tropical/Southern-Hemisphere impacts are robust; and the economic and
> security consequences are second-order but real. Literature-grounded sections are
> clearly flagged; the SST fields, indices and the European Monte-Carlo are live data.

## Data sources (all free / no credentials)

NOAA Climate Prediction Center (ONI · RONI · NAO · AO · QBO) · NOAA PMEL/GTMBA
(Warm Water Volume, from TAO/TRITON moorings + Argo + altimetry via GODAS) · Rutgers
Global Snow Lab · NOAA OISST v2.1 gridded SST via the CoastWatch ERDDAP.

## Reproduce it

```bash
pip install pandas numpy scipy requests matplotlib beautifulsoup4 lxml
python src/run_report.py        # -> data/results.json + data/figs/*.png
python report/build_html.py     # -> the English report
python report/localize.py extract        # collect translatable segments
python report/localize.py build-all       # -> report_<lang>.html + index.html
```

Source layout:

- `src/` — the analysis pipeline (`enso`, `nao`, `composite`, `teleconnection_mc`,
  `hazards`, `precursors`, `satellite`, `global_teleconnections`, `economy`, `conflict`).
- `report/build_html.py` — assembles the self-contained HTML.
- `report/localize.py` + `report/i18n/` — the 9-language localization engine.
- `docs/LANDSCAPE.md` — the full methods, model and observing-systems survey.
- `notebooks/` — a reproducible analysis notebook.

## License

Code under the [MIT License](LICENSE). The report is shared for research and
educational use; please cite the underlying scientific sources listed in the report's
References section.
