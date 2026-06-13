"""
ENSO precursors from satellite + in-situ observing systems -- no credentials.

This is the "dive deeper into satellite & sensor data" layer. The indices used
elsewhere (ONI/RONI) are *contemporaneous* -- they tell you the ENSO state now.
Precursors tell you what is *coming*, which is what a forecast needs:

  * Warm Water Volume (WWV) -- PMEL/GTMBA. The equatorial-Pacific upper-ocean
    heat content (volume of water > 20 C, 5N-5S, 120E-80W) from NCEP GODAS,
    which assimilates **TAO/TRITON moorings, Argo floats, XBTs and satellite
    altimetry**. Per the recharge-oscillator theory (Meinen & McPhaden 2000),
    WWV *leads* Nino-3.4 SST by ~2 quarters: the Pacific "charges" with warm
    water before an El Nino and discharges during it. This buys forecast lead
    time and is the single highest-value precursor for this project.

  * Eurasian October snow-cover extent -- Rutgers Global Snow Lab (satellite
    visible/IR snow mapping). A rapid October snow advance loads upward
    planetary-wave flux that can weaken the stratospheric polar vortex weeks
    later (Cohen's Snow Advance Index) -- i.e. it is a precursor of the *other*
    pathway in our Monte-Carlo engine (the SSW branch).

Both are plain-text HTTP, no key required.
"""
from __future__ import annotations

import io
import warnings
from dataclasses import dataclass

import numpy as np
import pandas as pd
import requests
from scipy import stats

warnings.filterwarnings("ignore", message="Unverified HTTPS request")

WWV_URL = "https://www.pmel.noaa.gov/tao/wwv/data/wwv.dat"
SNOW_EURASIA_URL = "https://climate.rutgers.edu/snowcover/files/moncov.eurasia.txt"
ANOM_BASE = (1981, 2010)      # PMEL WWV anomaly base period

# Season label -> centre calendar month, for aligning CPC ONI to a monthly axis.
_SEAS_MONTH = {"DJF": 1, "JFM": 2, "FMA": 3, "MAM": 4, "AMJ": 5, "MJJ": 6,
               "JJA": 7, "JAS": 8, "ASO": 9, "SON": 10, "OND": 11, "NDJ": 12}


# --------------------------------------------------------------------------- #
# Fetchers
# --------------------------------------------------------------------------- #
def fetch_wwv() -> pd.DataFrame:
    """PMEL Warm Water Volume. Columns: year, month, date, wwv (m^3), err."""
    r = requests.get(WWV_URL, timeout=30, verify=False)
    r.raise_for_status()
    rows = []
    for ln in r.text.splitlines():
        t = ln.split()
        if len(t) >= 2 and t[0].isdigit() and len(t[0]) == 6:
            yr, mo = int(t[0][:4]), int(t[0][4:])
            rows.append((yr, mo, float(t[1]), float(t[2]) if len(t) > 2 else np.nan))
    df = pd.DataFrame(rows, columns=["year", "month", "wwv", "err"])
    df["date"] = pd.to_datetime(dict(year=df.year, month=df.month, day=15))
    return df


def fetch_eurasia_snow() -> pd.DataFrame:
    """Rutgers Eurasia monthly snow-cover extent. Columns: year, month, sce_km2."""
    r = requests.get(SNOW_EURASIA_URL, timeout=30, verify=False)
    r.raise_for_status()
    rows = []
    for ln in r.text.splitlines():
        t = ln.split()
        if len(t) == 3 and t[0].isdigit():
            rows.append((int(t[0]), int(t[1]), float(t[2])))
    df = pd.DataFrame(rows, columns=["year", "month", "sce_km2"])
    df["date"] = pd.to_datetime(dict(year=df.year, month=df.month, day=15))
    return df


# --------------------------------------------------------------------------- #
# Anomalies
# --------------------------------------------------------------------------- #
def wwv_anomaly() -> pd.DataFrame:
    """Standardised WWV anomaly (seasonal cycle removed, 1981-2010 base).

    Adds columns: clim (per-month mean), anom (m^3), z (standardised).
    """
    df = fetch_wwv()
    base = df[(df.year >= ANOM_BASE[0]) & (df.year <= ANOM_BASE[1])]
    clim = base.groupby("month")["wwv"].mean()
    df["clim"] = df["month"].map(clim)
    df["anom"] = df["wwv"] - df["clim"]
    df["z"] = (df["anom"] - df["anom"].mean()) / df["anom"].std(ddof=1)
    return df


def oni_monthly() -> pd.DataFrame:
    """CPC ONI placed on a monthly axis (season centre month). Columns: date, oni."""
    from enso import fetch_oni
    o = fetch_oni()
    o = o[o["SEAS"].isin(_SEAS_MONTH)].copy()
    o["month"] = o["SEAS"].map(_SEAS_MONTH)
    o["date"] = pd.to_datetime(dict(year=o["YR"].astype(int), month=o["month"], day=15))
    return o[["date", "ONI"]].rename(columns={"ONI": "oni"}).dropna()


# --------------------------------------------------------------------------- #
# Lead-lag: does WWV lead ENSO?
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class LeadLag:
    lags_months: list[int]          # +k => WWV leads ONI by k months
    corr: list[float]
    peak_lag: int                   # lag of maximum correlation
    peak_corr: float
    corr_at_zero: float


def lead_lag_wwv_oni(max_lag: int = 18) -> LeadLag:
    """Cross-correlation of WWV anomaly with ONI at monthly lags.

    Positive lag k means WWV(t) is correlated with ONI(t + k): WWV leads.
    """
    w = wwv_anomaly()[["date", "z"]].rename(columns={"z": "wwv"})
    o = oni_monthly()
    m = (w.merge(o, on="date", how="inner")
          .sort_values("date").reset_index(drop=True))
    wv = m["wwv"].to_numpy(float)
    on = m["oni"].to_numpy(float)
    lags, corrs = [], []
    for k in range(-max_lag, max_lag + 1):
        if k >= 0:
            a, b = wv[:len(wv) - k], on[k:]
        else:
            a, b = wv[-k:], on[:len(on) + k]
        if len(a) > 24:
            corrs.append(float(np.corrcoef(a, b)[0, 1]))
            lags.append(k)
    peak_i = int(np.argmax(corrs))
    return LeadLag(
        lags_months=lags, corr=corrs,
        peak_lag=lags[peak_i], peak_corr=corrs[peak_i],
        corr_at_zero=corrs[lags.index(0)],
    )


@dataclass(frozen=True)
class PrecursorState:
    wwv_date: str
    wwv_z: float
    wwv_trend_6mo: float           # change in z over last 6 months
    interpretation: str
    snow_last_oct_km2: float
    snow_oct_z: float


def current_state() -> PrecursorState:
    """Latest precursor readings + a plain-language recharge interpretation."""
    w = wwv_anomaly().sort_values("date")
    last = w.iloc[-1]
    z = float(last["z"])
    trend = float(z - w.iloc[-7]["z"]) if len(w) > 7 else float("nan")
    if z > 0.8:
        interp = "strongly recharged -> elevated risk of El Nino development"
    elif z > 0.3:
        interp = "mildly recharged -> leaning toward warming"
    elif z < -0.8:
        interp = "strongly discharged -> El Nino unlikely / La Nina favoured"
    elif z < -0.3:
        interp = "mildly discharged -> leaning toward cooling"
    else:
        interp = "near neutral -> no strong precursor signal"

    snow = fetch_eurasia_snow()
    octs = snow[snow.month == 10]
    octz = ((octs["sce_km2"] - octs["sce_km2"].mean()) / octs["sce_km2"].std(ddof=1))
    snow_last = octs.iloc[-1] if len(octs) else None
    return PrecursorState(
        wwv_date=last["date"].strftime("%Y-%m"), wwv_z=z, wwv_trend_6mo=trend,
        interpretation=interp,
        snow_last_oct_km2=float(snow_last["sce_km2"]) if snow_last is not None else float("nan"),
        snow_oct_z=float(octz.iloc[-1]) if len(octz) else float("nan"),
    )


def summary() -> dict:
    ll = lead_lag_wwv_oni()
    st = current_state()
    return {"lead_lag": ll.__dict__, "state": st.__dict__}


if __name__ == "__main__":
    ll = lead_lag_wwv_oni()
    print(f"WWV->ONI cross-correlation (n lags={len(ll.lags_months)})")
    print(f"  peak r={ll.peak_corr:+.2f} at lag {ll.peak_lag:+d} months "
          f"(WWV {'leads' if ll.peak_lag>0 else 'lags'} ENSO)")
    print(f"  r at lag 0 = {ll.corr_at_zero:+.2f}")
    st = current_state()
    print(f"\nCurrent precursor state ({st.wwv_date}):")
    print(f"  WWV z={st.wwv_z:+.2f}  (6-mo trend {st.wwv_trend_6mo:+.2f})  -> {st.interpretation}")
    print(f"  last Oct Eurasia snow z={st.snow_oct_z:+.2f}")
