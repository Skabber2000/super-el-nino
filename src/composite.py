"""
Empirical ENSO -> European-NAO analysis (the *measured* signal).

This is the defensible, no-model layer: it joins the observed ENSO state
(ONI/RONI) with the observed late-winter (JFM) NAO and AO, then quantifies the
teleconnection that the Monte-Carlo engine (src/teleconnection_mc.py) is later
calibrated against:

  * tiered composites of JFM NAO (very-strong / strong / ... El Nino vs La Nina
    vs neutral) with bootstrap confidence intervals;
  * the El Nino / La Nina *asymmetry* (El Nino forces a larger N. Atlantic
    response -- Jimenez-Esteve & Domeisen 2020);
  * an OLS regression of JFM NAO on RONI (the warming-era index) and on ONI;
  * a QBO split (Holton-Tan: easterly QBO winters lean more negative-NAO).

All inputs are no-credential NOAA CPC feeds. Results are returned as plain
dataclasses / dicts so the report layer can render them without re-running.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict

import numpy as np
import pandas as pd
from scipy import stats

from enso import build_winters
import nao as nao_mod

RNG_SEED = 20260613
_BOOT = 10000


# --------------------------------------------------------------------------- #
# Build the joined winter table
# --------------------------------------------------------------------------- #
def joined_winters() -> pd.DataFrame:
    """One row per winter with ENSO state + JFM NAO/AO + QBO phase.

    Columns: djf_year, winter, oni_djf, roni_djf, enso (signed index, RONI if
    available else ONI), phase, tier, is_super, NAO_JFM, NAO_DJF, AO_JFM,
    QBO_NDJ, QBO_PHASE.
    """
    winters = build_winters()
    base = pd.DataFrame([{
        "djf_year": w.djf_year, "winter": w.winter,
        "oni_djf": w.oni_djf, "roni_djf": w.roni_djf,
        "phase": w.phase, "tier": w.tier, "is_super": w.is_super,
    } for w in winters])

    df = (base
          .merge(nao_mod.nao_jfm(), on="djf_year", how="left")
          .merge(nao_mod.nao_djf(), on="djf_year", how="left")
          .merge(nao_mod.ao_jfm(), on="djf_year", how="left")
          .merge(nao_mod.qbo_winter_phase(), on="djf_year", how="left"))

    # Warming-era predictor: RONI where present, else ONI.
    df["enso"] = df["roni_djf"].where(df["roni_djf"].notna(), df["oni_djf"])
    return df.dropna(subset=["NAO_JFM"]).reset_index(drop=True)


# --------------------------------------------------------------------------- #
# Composites
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class Composite:
    label: str
    n: int
    mean_nao: float
    ci_lo: float            # 5th pct of bootstrap mean
    ci_hi: float            # 95th pct
    mean_ao: float
    members: list[str]      # winters in the group


def _bootstrap_ci(x: np.ndarray, rng: np.random.Generator,
                  lo: float = 5, hi: float = 95) -> tuple[float, float]:
    if len(x) == 0:
        return (float("nan"), float("nan"))
    idx = rng.integers(0, len(x), size=(_BOOT, len(x)))
    means = x[idx].mean(axis=1)
    return float(np.percentile(means, lo)), float(np.percentile(means, hi))


def _composite(df: pd.DataFrame, label: str,
               rng: np.random.Generator) -> Composite:
    nao = df["NAO_JFM"].to_numpy(dtype=float)
    ao = df["AO_JFM"].dropna().to_numpy(dtype=float)
    lo, hi = _bootstrap_ci(nao, rng)
    return Composite(
        label=label, n=len(df),
        mean_nao=float(np.mean(nao)) if len(nao) else float("nan"),
        ci_lo=lo, ci_hi=hi,
        mean_ao=float(np.mean(ao)) if len(ao) else float("nan"),
        members=df["winter"].tolist(),
    )


def tiered_composites(df: pd.DataFrame | None = None) -> dict[str, Composite]:
    """JFM-NAO composites for each ENSO category."""
    if df is None:
        df = joined_winters()
    rng = np.random.default_rng(RNG_SEED)
    en = df[df["phase"] == "El Nino"]
    ln = df[df["phase"] == "La Nina"]
    groups = {
        "Very strong El Nino": en[en["tier"] == "very strong"],
        "Strong El Nino": en[en["tier"] == "strong"],
        "Strong+ El Nino (>=1.5)": en[en["tier"].isin(["very strong", "strong"])],
        "Moderate El Nino": en[en["tier"] == "moderate"],
        "Weak El Nino": en[en["tier"] == "weak"],
        "All El Nino": en,
        "Neutral": df[df["phase"] == "Neutral"],
        "All La Nina": ln,
        "Strong+ La Nina (<=-1.5)": ln[ln["tier"].isin(["very strong", "strong"])],
        "Climatology (all)": df,
    }
    return {k: _composite(v, k, rng) for k, v in groups.items() if len(v) > 0}


# --------------------------------------------------------------------------- #
# Asymmetry & significance vs climatology
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class AsymmetryResult:
    en_strong_mean: float
    ln_strong_mean: float
    en_strong_n: int
    ln_strong_n: int
    asymmetry_ratio: float   # |EN response| / |LN response|
    super_minus_clim: float  # very-strong EN NAO minus climatology
    super_p_value: float     # one-sided P(super NAO <= clim) under permutation


def asymmetry_and_significance(df: pd.DataFrame | None = None) -> AsymmetryResult:
    if df is None:
        df = joined_winters()
    clim = float(df["NAO_JFM"].mean())
    en = df[(df["phase"] == "El Nino") & (df["tier"].isin(["very strong", "strong"]))]
    ln = df[(df["phase"] == "La Nina") & (df["tier"].isin(["very strong", "strong"]))]
    en_mean = float(en["NAO_JFM"].mean())
    ln_mean = float(ln["NAO_JFM"].mean())
    en_resp, ln_resp = abs(en_mean - clim), abs(ln_mean - clim)
    ratio = en_resp / ln_resp if ln_resp > 1e-9 else float("inf")

    # Permutation test: is the very-strong El Nino composite more negative than
    # a random draw of the same size from all winters?
    sup = df[df["is_super"]]["NAO_JFM"].to_numpy(dtype=float)
    allv = df["NAO_JFM"].to_numpy(dtype=float)
    rng = np.random.default_rng(RNG_SEED)
    if len(sup) > 0:
        obs = float(sup.mean())
        draws = rng.choice(allv, size=(_BOOT, len(sup)), replace=True).mean(axis=1)
        p = float((draws <= obs).mean())
    else:
        obs, p = float("nan"), float("nan")
    return AsymmetryResult(
        en_strong_mean=en_mean, ln_strong_mean=ln_mean,
        en_strong_n=len(en), ln_strong_n=len(ln),
        asymmetry_ratio=ratio,
        super_minus_clim=obs - clim if not np.isnan(obs) else float("nan"),
        super_p_value=p,
    )


# --------------------------------------------------------------------------- #
# Regression: JFM NAO ~ ENSO index
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class RegressionResult:
    predictor: str
    n: int
    slope: float
    intercept: float
    r: float
    r2: float
    p_value: float
    resid_std: float         # std of residuals = the irreducible internal noise


def regress_nao(predictor: str = "enso",
                df: pd.DataFrame | None = None) -> RegressionResult:
    if df is None:
        df = joined_winters()
    sub = df.dropna(subset=[predictor, "NAO_JFM"])
    x = sub[predictor].to_numpy(dtype=float)
    y = sub["NAO_JFM"].to_numpy(dtype=float)
    res = stats.linregress(x, y)
    resid = y - (res.slope * x + res.intercept)
    return RegressionResult(
        predictor=predictor, n=len(x),
        slope=float(res.slope), intercept=float(res.intercept),
        r=float(res.rvalue), r2=float(res.rvalue ** 2),
        p_value=float(res.pvalue), resid_std=float(np.std(resid, ddof=2)),
    )


# --------------------------------------------------------------------------- #
# QBO conditioning (Holton-Tan)
# --------------------------------------------------------------------------- #
def qbo_conditioned_nao(df: pd.DataFrame | None = None) -> dict[str, float]:
    """Mean JFM NAO for El Nino winters split by QBO phase."""
    if df is None:
        df = joined_winters()
    en = df[(df["phase"] == "El Nino") & df["QBO_PHASE"].notna()]
    out = {}
    for ph in ("E", "W"):
        g = en[en["QBO_PHASE"] == ph]["NAO_JFM"]
        out[f"el_nino_qbo_{ph}_mean"] = float(g.mean()) if len(g) else float("nan")
        out[f"el_nino_qbo_{ph}_n"] = int(len(g))
    return out


def full_analysis() -> dict:
    """Run everything and return a JSON-serialisable dict for the report."""
    df = joined_winters()
    comps = tiered_composites(df)
    return {
        "n_winters": int(len(df)),
        "year_range": [int(df["djf_year"].min()), int(df["djf_year"].max())],
        "composites": {k: asdict(v) for k, v in comps.items()},
        "asymmetry": asdict(asymmetry_and_significance(df)),
        "regression_roni": asdict(regress_nao("enso", df)),
        "regression_oni": asdict(regress_nao("oni_djf", df)),
        "qbo": qbo_conditioned_nao(df),
    }


if __name__ == "__main__":
    a = full_analysis()
    print(f"Joined {a['n_winters']} winters {a['year_range']}\n")
    print(f"{'category':<28}{'n':>3}{'NAO_JFM':>9}  90% CI")
    for k, c in a["composites"].items():
        print(f"{k:<28}{c['n']:>3}{c['mean_nao']:>+9.2f}  "
              f"[{c['ci_lo']:+.2f}, {c['ci_hi']:+.2f}]")
    asym = a["asymmetry"]
    print(f"\nAsymmetry (strong+ EN vs LN): EN={asym['en_strong_mean']:+.2f} "
          f"LN={asym['ln_strong_mean']:+.2f}  ratio={asym['asymmetry_ratio']:.2f}")
    print(f"Super-EN minus climatology: {asym['super_minus_clim']:+.2f} "
          f"(perm p={asym['super_p_value']:.3f})")
    r = a["regression_roni"]
    print(f"\nNAO_JFM ~ RONI: slope={r['slope']:+.3f}/C  r={r['r']:+.2f} "
          f"r2={r['r2']:.2f}  p={r['p_value']:.3f}  resid_std={r['resid_std']:.2f}")
    print(f"QBO split: {a['qbo']}")
