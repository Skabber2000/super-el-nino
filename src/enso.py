"""
ENSO state ingestion — runnable with NO credentials.

Pulls the official NOAA CPC ENSO indices over plain HTTP:
  * ONI  — Oceanic Nino Index (the official El Nino/La Nina definition)
  * RONI — Relative Oceanic Nino Index (trend-removed; the right index in the
           warming era — see docs/LANDSCAPE.md sec 1)

Classifies events into NOAA tiers and flags "super" (very strong, >= +2.0 C)
El Nino winters, which are the events with the strongest documented European
late-winter teleconnection signal.

No API key required. Just `pip install pandas requests`.
"""
from __future__ import annotations

import io
from dataclasses import dataclass

import pandas as pd
import requests

CPC_BASE = "https://www.cpc.ncep.noaa.gov/data/indices"
ONI_URL = f"{CPC_BASE}/oni.ascii.txt"
RONI_URL = f"{CPC_BASE}/RONI.ascii.txt"

# NOAA event tiers, keyed on the DJF (peak-season) anomaly magnitude.
TIERS = [
    (2.0, "very strong"),   # informally "super" El Nino
    (1.5, "strong"),
    (1.0, "moderate"),
    (0.5, "weak"),
]
# An ENSO event requires the >= |0.5| anomaly to persist for 5 overlapping
# 3-month seasons; for winter classification we use the DJF value as the proxy
# peak (sufficient for event ranking — see LANDSCAPE.md).
EVENT_THRESHOLD = 0.5
SUPER_THRESHOLD = 2.0


@dataclass(frozen=True)
class ENSOWinter:
    """One El Nino / La Nina winter, labelled by the year of its January."""
    winter: str          # e.g. "1997/98"
    djf_year: int        # year of the January (1998 for 1997/98)
    oni_djf: float
    roni_djf: float | None
    phase: str           # "El Nino" | "La Nina" | "Neutral"
    tier: str            # "very strong" | "strong" | ... | "neutral"
    is_super: bool       # very-strong El Nino by ONI


def _fetch_cpc_ascii(url: str, value_col: str) -> pd.DataFrame:
    """Fetch a whitespace-delimited CPC index file -> tidy DataFrame.

    Returns columns: SEAS (3-mo season label), YR (int), <value_col> (float).
    """
    resp = requests.get(url, timeout=30)
    resp.raise_for_status()
    df = pd.read_csv(io.StringIO(resp.text), sep=r"\s+")
    df.columns = [c.upper() for c in df.columns]
    # CPC ONI file: SEAS YR TOTAL ANOM ; RONI file: SEAS YR ... ANOM
    if "ANOM" not in df.columns:
        raise ValueError(f"Unexpected CPC format at {url}: columns={list(df.columns)}")
    out = df[["SEAS", "YR", "ANOM"]].copy()
    out = out.rename(columns={"ANOM": value_col})
    out["YR"] = out["YR"].astype(int)
    out[value_col] = pd.to_numeric(out[value_col], errors="coerce")
    return out


def fetch_oni() -> pd.DataFrame:
    """Official Oceanic Nino Index, tidy. Columns: SEAS, YR, ONI."""
    return _fetch_cpc_ascii(ONI_URL, "ONI")


def fetch_roni() -> pd.DataFrame | None:
    """Relative ONI (trend-removed). Returns None if the file is unavailable."""
    try:
        return _fetch_cpc_ascii(RONI_URL, "RONI")
    except (requests.RequestException, ValueError):
        return None


def _classify(djf_anom: float) -> tuple[str, str, bool]:
    """(phase, tier, is_super) from a DJF anomaly value."""
    mag = abs(djf_anom)
    if mag < EVENT_THRESHOLD:
        return "Neutral", "neutral", False
    phase = "El Nino" if djf_anom > 0 else "La Nina"
    tier = "weak"
    for thr, name in TIERS:
        if mag >= thr:
            tier = name
            break
    is_super = phase == "El Nino" and djf_anom >= SUPER_THRESHOLD
    return phase, tier, is_super


def build_winters() -> list[ENSOWinter]:
    """Assemble per-winter ENSO classification from the DJF season rows."""
    oni = fetch_oni()
    roni = fetch_roni()
    roni_lookup = {}
    if roni is not None:
        roni_lookup = {
            (r.SEAS, int(r.YR)): float(r.RONI)
            for r in roni.itertuples()
            if pd.notna(r.RONI)
        }

    winters: list[ENSOWinter] = []
    for row in oni[oni["SEAS"] == "DJF"].itertuples():
        yr = int(row.YR)             # YR is the January year for DJF
        oni_val = float(row.ONI)
        if pd.isna(oni_val):
            continue
        phase, tier, is_super = _classify(oni_val)
        winters.append(
            ENSOWinter(
                winter=f"{yr - 1}/{str(yr)[-2:]}",
                djf_year=yr,
                oni_djf=round(oni_val, 2),
                roni_djf=roni_lookup.get(("DJF", yr)),
                phase=phase,
                tier=tier,
                is_super=is_super,
            )
        )
    return winters


def super_el_nino_winters() -> list[ENSOWinter]:
    """The very-strong El Nino winters (ONI DJF >= +2.0 C)."""
    return [w for w in build_winters() if w.is_super]


if __name__ == "__main__":
    winters = build_winters()
    print(f"Loaded {len(winters)} ENSO winters from NOAA CPC ({winters[0].winter} "
          f"-> {winters[-1].winter})\n")

    print("=== SUPER (very strong) El Nino winters - strongest Europe signal ===")
    print(f"{'winter':<9} {'ONI':>6} {'RONI':>6}  note")
    for w in super_el_nino_winters():
        roni = f"{w.roni_djf:+.2f}" if w.roni_djf is not None else "  n/a"
        note = ""
        if w.roni_djf is not None and w.roni_djf < SUPER_THRESHOLD:
            note = "<- 'super' by ONI but only strong by RONI (warming-era inflation)"
        print(f"{w.winter:<9} {w.oni_djf:+6.2f} {roni:>6}  {note}")

    print("\n=== last 6 winters ===")
    for w in winters[-6:]:
        roni = f"{w.roni_djf:+.2f}" if w.roni_djf is not None else "n/a"
        print(f"{w.winter:<9} ONI={w.oni_djf:+.2f} RONI={roni:>6}  {w.phase} ({w.tier})")
