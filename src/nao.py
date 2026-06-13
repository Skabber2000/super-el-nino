"""
North Atlantic Oscillation (NAO), Arctic Oscillation (AO) and Quasi-Biennial
Oscillation (QBO) ingestion -- runnable with NO credentials.

These three indices are the *mediators* through which the ENSO signal reaches
Europe (see docs/LANDSCAPE.md sec.2):

  * NAO  -- the dominant winter mode of European weather. Negative NAO => cold
           N. Europe, wet Mediterranean, southward-shifted storm track.
  * AO   -- the hemispheric annular mode; closely tied to the stratospheric
           polar vortex / sudden stratospheric warmings (SSWs).
  * QBO  -- equatorial stratospheric wind regime that modulates how strongly an
           El Nino projects onto the polar vortex (Holton-Tan).

All three are pulled directly from NOAA CPC over plain HTTP. No API key.
"""
from __future__ import annotations

import io
from dataclasses import dataclass

import numpy as np
import pandas as pd
import requests

NAO_URL = (
    "https://www.cpc.ncep.noaa.gov/products/precip/CWlink/pna/"
    "norm.nao.monthly.b5001.current.ascii.table"
)
AO_URL = (
    "https://www.cpc.ncep.noaa.gov/products/precip/CWlink/daily_ao_index/"
    "monthly.ao.index.b50.current.ascii"
)
QBO_URL = "https://www.cpc.ncep.noaa.gov/data/indices/qbo.u30.index"

_MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
           "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
_MISSING = {-999.0, -99.99, 999.0, 99.99}


# --------------------------------------------------------------------------- #
# Fetchers -> long (tidy) monthly frames: columns [YEAR, MONTH, <value_col>]
# --------------------------------------------------------------------------- #
def _wide_table_to_long(text: str, value_col: str) -> pd.DataFrame:
    """Parse a 'YEAR Jan Feb ... Dec' wide CPC table into long form."""
    df = pd.read_csv(io.StringIO(text), sep=r"\s+", engine="python")
    # The 12 month headers leave the year column unnamed, so pandas parks the
    # year on the index. Recover it as an explicit column.
    df = df.reset_index().rename(columns={"index": "year"})
    df.columns = [str(c).strip().lower() for c in df.columns]
    year_col = df.columns[0]
    month_cols = [c for c in df.columns if c[:3] in {m.lower() for m in _MONTHS}]
    long = df.melt(id_vars=[year_col], value_vars=month_cols,
                   var_name="mon", value_name=value_col)
    long = long.rename(columns={year_col: "YEAR"})
    long["YEAR"] = pd.to_numeric(long["YEAR"], errors="coerce")
    long = long.dropna(subset=["YEAR"])
    long["YEAR"] = long["YEAR"].astype(int)
    long["MONTH"] = long["mon"].str[:3].str.capitalize().map(
        {m: i + 1 for i, m in enumerate(_MONTHS)})
    long[value_col] = pd.to_numeric(long[value_col], errors="coerce")
    long.loc[long[value_col].isin(_MISSING), value_col] = np.nan
    return long[["YEAR", "MONTH", value_col]].dropna().reset_index(drop=True)


def fetch_nao() -> pd.DataFrame:
    """CPC normalized monthly NAO, long form. Columns: YEAR, MONTH, NAO."""
    r = requests.get(NAO_URL, timeout=30)
    r.raise_for_status()
    return _wide_table_to_long(r.text, "NAO")


def fetch_ao() -> pd.DataFrame:
    """CPC monthly AO index, long form. Columns: YEAR, MONTH, AO.

    Source layout is three columns: YEAR MONTH VALUE.
    """
    r = requests.get(AO_URL, timeout=30)
    r.raise_for_status()
    df = pd.read_csv(io.StringIO(r.text), sep=r"\s+", header=None,
                     names=["YEAR", "MONTH", "AO"], engine="python")
    for c in ("YEAR", "MONTH"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["AO"] = pd.to_numeric(df["AO"], errors="coerce")
    df = df.dropna()
    df["YEAR"] = df["YEAR"].astype(int)
    df["MONTH"] = df["MONTH"].astype(int)
    df.loc[df["AO"].isin(_MISSING), "AO"] = np.nan
    return df.dropna().reset_index(drop=True)


def fetch_qbo() -> pd.DataFrame:
    """CPC 30 mb equatorial zonal wind (QBO), long form.

    Columns: YEAR, MONTH, QBO  (units m/s *10 in source; sign is what matters:
    positive = westerly/QBO-W, negative = easterly/QBO-E).
    """
    r = requests.get(QBO_URL, timeout=30)
    r.raise_for_status()
    rows = []
    for line in r.text.splitlines():
        parts = line.split()
        if len(parts) >= 13 and parts[0].isdigit() and len(parts[0]) == 4:
            yr = int(parts[0])
            for mi, tok in enumerate(parts[1:13], start=1):
                try:
                    rows.append((yr, mi, float(tok)))
                except ValueError:
                    pass
    df = pd.DataFrame(rows, columns=["YEAR", "MONTH", "QBO"])
    df.loc[df["QBO"].isin(_MISSING), "QBO"] = np.nan
    # The file stacks ORIGINAL + STANDARDIZED blocks (years repeat); keep the
    # first (ORIGINAL, m/s) occurrence of each year-month.
    df = df.drop_duplicates(subset=["YEAR", "MONTH"], keep="first")
    return df.dropna().reset_index(drop=True)


# --------------------------------------------------------------------------- #
# Seasonal aggregation
# --------------------------------------------------------------------------- #
def _season_mean(long: pd.DataFrame, value_col: str,
                 months: tuple[int, ...]) -> pd.DataFrame:
    """Mean of `value_col` over the given calendar months, labelled by the
    January year of the winter. DJF straddles years: Dec(y-1)+Jan(y)+Feb(y)
    are all attributed to winter year y.
    """
    df = long.copy()
    # Shift December into the *following* year's winter bucket.
    df["WYEAR"] = np.where(df["MONTH"] == 12, df["YEAR"] + 1, df["YEAR"])
    df = df[df["MONTH"].isin(months)]
    g = (df.groupby("WYEAR")[value_col]
           .agg(["mean", "count"])
           .rename(columns={"mean": value_col, "count": "n"}))
    g = g[g["n"] == len(months)]          # complete seasons only
    return g[[value_col]].reset_index().rename(columns={"WYEAR": "djf_year"})


def nao_jfm() -> pd.DataFrame:
    """Jan-Feb-Mar mean NAO per winter (the late-winter teleconnection window)."""
    return _season_mean(fetch_nao(), "NAO", (1, 2, 3)).rename(
        columns={"NAO": "NAO_JFM"})


def nao_djf() -> pd.DataFrame:
    """Dec-Jan-Feb mean NAO per winter."""
    return _season_mean(fetch_nao(), "NAO", (12, 1, 2)).rename(
        columns={"NAO": "NAO_DJF"})


def ao_jfm() -> pd.DataFrame:
    return _season_mean(fetch_ao(), "AO", (1, 2, 3)).rename(
        columns={"AO": "AO_JFM"})


def qbo_winter_phase() -> pd.DataFrame:
    """QBO phase for each winter, taken from the early-winter (NDJ) 30 mb wind.

    Returns columns: djf_year, QBO_NDJ (signed), QBO_PHASE ('W' | 'E').
    Holton-Tan: QBO-E winters favour a weaker polar vortex / more SSWs.
    """
    ndj = _season_mean(fetch_qbo(), "QBO", (11, 12, 1)).rename(
        columns={"QBO": "QBO_NDJ"})
    ndj["QBO_PHASE"] = np.where(ndj["QBO_NDJ"] >= 0, "W", "E")
    return ndj


@dataclass(frozen=True)
class MediatorClimatology:
    """Climatological distribution of JFM NAO used to define terciles."""
    mean: float
    std: float
    lower_tercile: float   # 33rd percentile
    upper_tercile: float   # 67th percentile
    values: np.ndarray     # the full JFM NAO sample (for plotting/MC calib)


def nao_climatology(start_year: int = 1951) -> MediatorClimatology:
    """Empirical JFM-NAO climatology and terciles from `start_year` onward."""
    j = nao_jfm()
    j = j[j["djf_year"] >= start_year]
    vals = j["NAO_JFM"].to_numpy(dtype=float)
    return MediatorClimatology(
        mean=float(np.mean(vals)),
        std=float(np.std(vals, ddof=1)),
        lower_tercile=float(np.percentile(vals, 100 / 3)),
        upper_tercile=float(np.percentile(vals, 200 / 3)),
        values=vals,
    )


if __name__ == "__main__":
    j = nao_jfm()
    print(f"JFM NAO: {len(j)} winters {int(j.djf_year.min())}-{int(j.djf_year.max())}")
    clim = nao_climatology()
    print(f"climatology mean={clim.mean:+.3f} std={clim.std:.3f} "
          f"terciles=[{clim.lower_tercile:+.2f}, {clim.upper_tercile:+.2f}]")
    q = qbo_winter_phase()
    print(f"QBO winters: {len(q)}  ({(q.QBO_PHASE=='E').sum()} easterly)")
    print(q.tail(5).to_string(index=False))
