"""
Satellite gridded SST imaging + simulations -- no credentials.

Goes beyond the derived indices to the actual *gridded fields* behind them. Data
is NOAA OISST v2.1 (Optimum Interpolation SST) served from the NOAA CoastWatch
ERDDAP as plain CSV -- a blended **satellite (AVHRR) + in-situ** SST analysis on a
0.25 deg global grid, with a built-in anomaly variable.

Capabilities:
  * `fetch_sst_anom`  -- pull a gridded SST-anomaly field for any date/region.
  * `super_composite` -- average the field over the super-El-Nino Januaries
                         (1983, 1998, 2016) -> the canonical "El Nino tongue".
  * `nino34_from_grid`-- recompute the Nino-3.4 index *from the imagery* and
                         validate it against the official CPC ONI (a simulation
                         that reproduces the index from raw satellite fields).

ERDDAP griddap CSV pattern (0-360 longitude dataset avoids a dateline wrap):
  .../griddap/ncdcOisst21Agg.csv?anom[(t0):tstride:(t1)][(0):1:(0)]
                                     [(lat0):stride:(lat1)][(lon0):stride:(lon1)]
"""
from __future__ import annotations

import io
import warnings
from dataclasses import dataclass

import numpy as np
import pandas as pd
import requests

warnings.filterwarnings("ignore", message="Unverified HTTPS request")

ERDDAP = "https://coastwatch.pfeg.noaa.gov/erddap/griddap/ncdcOisst21Agg.csv"

# Tropical-Pacific imaging window (0-360 longitude).
TROPACIFIC = dict(lat=(-25, 25), lon=(120, 290))
# Near-global window for the planetary-scale teleconnection view.
GLOBAL = dict(lat=(-60, 70), lon=(0, 360))
# Nino-3.4 region: 5S-5N, 170W-120W  ->  lon 190-240 in 0-360.
NINO34 = dict(lat=(-5, 5), lon=(190, 240))
SUPER_JANS = ["1983-01-15", "1998-01-15", "2016-01-15"]


def _query(var: str, date0: str, date1: str, lat: tuple, lon: tuple,
           stride: int = 4, tstride: int = 1) -> str:
    return (f"{ERDDAP}?{var}"
            f"%5B({date0}):{tstride}:({date1})%5D"
            f"%5B(0.0):1:(0.0)%5D"
            f"%5B({lat[0]}):{stride}:({lat[1]})%5D"
            f"%5B({lon[0]}):{stride}:({lon[1]})%5D")


def _get_csv(url: str) -> pd.DataFrame:
    r = requests.get(url, timeout=120, verify=False)
    r.raise_for_status()
    df = pd.read_csv(io.StringIO(r.text), skiprows=[1])   # row 1 = units
    df = df.rename(columns={"latitude": "lat", "longitude": "lon"})
    for c in ("lat", "lon", "anom", "sst"):
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")
    return df


def fetch_sst_anom(date: str, region: dict = TROPACIFIC,
                   stride: int = 4) -> pd.DataFrame:
    """Gridded SST-anomaly field for one date. Columns: time, lat, lon, anom."""
    url = _query("anom", date, date, region["lat"], region["lon"], stride)
    return _get_csv(url)[["time", "lat", "lon", "anom"]]


@dataclass(frozen=True)
class Grid2D:
    lats: np.ndarray
    lons: np.ndarray
    values: np.ndarray     # shape (nlat, nlon), NaN over land


def to_grid(df: pd.DataFrame, value: str = "anom") -> Grid2D:
    """Pivot a tidy field to a 2-D array for imaging."""
    piv = df.pivot_table(index="lat", columns="lon", values=value)
    return Grid2D(lats=piv.index.to_numpy(float),
                  lons=piv.columns.to_numpy(float),
                  values=piv.to_numpy(float))


def super_composite(region: dict = TROPACIFIC, stride: int = 4) -> Grid2D:
    """Mean SST-anomaly field over the three super-El-Nino Januaries."""
    stack = []
    ref = None
    for d in SUPER_JANS:
        g = to_grid(fetch_sst_anom(d, region, stride))
        stack.append(g.values)
        ref = g
    comp = np.nanmean(np.stack(stack), axis=0)
    return Grid2D(lats=ref.lats, lons=ref.lons, values=comp)


def latest_date() -> str:
    """Most recent available OISST date (ISO yyyy-mm-dd)."""
    url = (f"{ERDDAP}?anom%5Blast%5D%5B(0.0):1:(0.0)%5D"
           f"%5B(0):1:(0)%5D%5B(190):1:(190)%5D")
    df = _get_csv(url)
    return str(df["time"].iloc[0])[:10]


# --------------------------------------------------------------------------- #
# Simulation: recompute Nino-3.4 from the imagery, validate vs CPC ONI
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class NinoValidation:
    dates: list[str]
    nino34_grid: list[float]    # computed from satellite field
    oni_cpc: list[float]        # official CPC ONI (aligned)
    correlation: float
    rmse: float


def nino34_series(date0: str, date1: str, tstride: int = 30) -> pd.DataFrame:
    """Area-mean SST anomaly over the Nino-3.4 box per time step (from imagery).

    tstride in days (OISST is daily); 30 ~ monthly sampling.
    Columns: date, nino34.
    """
    url = _query("anom", date0, date1, NINO34["lat"], NINO34["lon"],
                 stride=4, tstride=tstride)
    df = _get_csv(url)
    df["date"] = pd.to_datetime(df["time"]).dt.tz_localize(None)
    g = df.groupby("date")["anom"].mean().reset_index()
    return g.rename(columns={"anom": "nino34"})


def validate_nino34(date0: str = "2012-01-01",
                    date1: str = "2026-04-01") -> NinoValidation:
    """Compare satellite-derived Nino-3.4 with the official CPC ONI."""
    from precursors import oni_monthly
    sat = nino34_series(date0, date1)
    sat["ym"] = sat["date"].dt.to_period("M")
    oni = oni_monthly()
    oni["ym"] = pd.to_datetime(oni["date"]).dt.to_period("M")
    m = sat.merge(oni[["ym", "oni"]], on="ym", how="inner").dropna()
    a, b = m["nino34"].to_numpy(float), m["oni"].to_numpy(float)
    corr = float(np.corrcoef(a, b)[0, 1]) if len(a) > 2 else float("nan")
    rmse = float(np.sqrt(np.mean((a - b) ** 2))) if len(a) else float("nan")
    return NinoValidation(
        dates=[str(d)[:10] for d in m["date"]],
        nino34_grid=[round(float(v), 3) for v in a],
        oni_cpc=[round(float(v), 3) for v in b],
        correlation=corr, rmse=rmse)


def summary() -> dict:
    v = validate_nino34()
    return {"latest_date": latest_date(),
            "nino34_validation": {"correlation": v.correlation, "rmse": v.rmse,
                                  "n": len(v.dates)}}


if __name__ == "__main__":
    print("latest OISST:", latest_date())
    v = validate_nino34()
    print(f"Satellite Nino-3.4 vs CPC ONI: r={v.correlation:.3f} "
          f"RMSE={v.rmse:.3f}C over {len(v.dates)} months")
    comp = super_composite()
    print(f"super composite grid: {comp.values.shape}, "
          f"peak +{np.nanmax(comp.values):.1f}C in the cold-tongue region")
