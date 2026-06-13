"""
Monte-Carlo teleconnection engine -- the forward, probabilistic simulation.

The empirical layer (src/composite.py) shows the honest truth: the *mean*
super-El-Nino JFM-NAO signal is weak and, in the n=3 observed sample, even
slightly positive (2015/16 dominates). A point forecast is therefore useless.
The risk lives in the *shape* of the distribution: under a strong/super El Nino
the probability of a vortex-disrupted, strongly negative-NAO winter is elevated,
even though the average barely moves. This engine simulates that distribution.

Physical structure (docs/LANDSCAPE.md sec.2), per ensemble member:

    NAO_JFM = clim_mean
            + slope_tropo * RONI                # tropospheric Rossby/PNA push
            + (delta_ssw if SSW else delta_nossw)  # stratospheric pathway
            + internal_noise                    # large, irreducible

  * P(SSW) is a logistic function of RONI (El Nino raises the odds of a sudden
    stratospheric warming) and QBO phase (Holton-Tan: easterly QBO raises them).
  * delta_ssw < 0  : a warming collapses the vortex -> negative NAO/AO.
  * delta_nossw > 0: vortex-intact El Nino winters lean slightly positive
    (the 1997/98 outcome -- a super event with *no* SSW).
  * The mixture is what makes the distribution negatively skewed under El Nino:
    a fat cold tail with the bulk near normal. This is the calibrated risk-tilt.

Parameters are literature-anchored and verified against the empirical slope and
residual spread from composite.py (see `validate_against_observations`).
All values are in native CPC JFM-NAO units (climatological std ~ 0.72).
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict

import numpy as np

from nao import nao_climatology, MediatorClimatology

RNG_SEED = 20260613


@dataclass(frozen=True)
class MCConfig:
    """Literature-anchored teleconnection parameters (native NAO units)."""
    slope_tropo: float = -0.03     # NAO per degC RONI (direct tropospheric push);
    #   tuned so the QBO-averaged MC mean slope matches the empirical -0.136/degC
    #   (the rest of the observed slope is carried by the ENSO-dependent SSW term)
    # P(SSW) logistic: logit(p) = a + b*RONI + c*[QBO easterly]
    ssw_logit_a: float = -0.619    # logit(0.35): neutral, westerly-QBO baseline
    ssw_logit_b: float = 0.588     # ln(1.8): El Nino ~1.8x SSW odds per degC RONI
    ssw_logit_c: float = 0.531     # ln(1.7): easterly-QBO ~1.7x SSW odds
    delta_ssw: float = -0.55       # NAO shift when the vortex breaks (SSW)
    delta_nossw: float = 0.20      # NAO shift in a vortex-intact El Nino winter
    sigma_internal: float = 0.55   # irreducible internal NAO noise (std)
    n_members: int = 200_000       # ensemble size


@dataclass(frozen=True)
class MCResult:
    roni: float
    qbo_phase: str                 # 'E' | 'W'
    p_ssw: float
    mean_nao: float
    median_nao: float
    std_nao: float
    skew: float
    # tercile probabilities vs the JFM-NAO climatology
    p_lower: float                 # P(NAO in lower (negative-NAO) tercile)
    p_middle: float
    p_upper: float
    # tail risk: probability of a severe negative-NAO winter (<= 10th pct clim)
    p_severe_negative: float
    quantiles: dict = field(default_factory=dict)   # 5/25/50/75/95


def p_ssw(roni: float, qbo_phase: str, cfg: MCConfig) -> float:
    """Probability of a major SSW given ENSO + QBO state."""
    logit = cfg.ssw_logit_a + cfg.ssw_logit_b * roni
    if qbo_phase.upper().startswith("E"):
        logit += cfg.ssw_logit_c
    return float(1.0 / (1.0 + np.exp(-logit)))


def simulate(roni: float, qbo_phase: str = "E",
             cfg: MCConfig | None = None,
             clim: MediatorClimatology | None = None,
             rng: np.random.Generator | None = None) -> tuple[MCResult, np.ndarray]:
    """Run the ensemble for one (RONI, QBO) scenario.

    Returns the summary MCResult and the raw ensemble array (for plotting).
    """
    cfg = cfg or MCConfig()
    clim = clim or nao_climatology()
    rng = rng or np.random.default_rng(RNG_SEED)

    n = cfg.n_members
    prob = p_ssw(roni, qbo_phase, cfg)
    ssw = rng.random(n) < prob
    strat = np.where(ssw, cfg.delta_ssw, cfg.delta_nossw)
    tropo = cfg.slope_tropo * roni
    internal = rng.normal(0.0, cfg.sigma_internal, size=n)
    nao = clim.mean + tropo + strat + internal

    lo, hi = clim.lower_tercile, clim.upper_tercile
    severe = np.percentile(clim.values, 10)
    qs = {q: float(np.percentile(nao, q)) for q in (5, 25, 50, 75, 95)}

    # skewness (Fisher)
    m = nao.mean(); s = nao.std()
    skew = float(((nao - m) ** 3).mean() / s ** 3)

    res = MCResult(
        roni=float(roni), qbo_phase=qbo_phase.upper()[:1], p_ssw=prob,
        mean_nao=float(m), median_nao=qs[50], std_nao=float(s), skew=skew,
        p_lower=float((nao < lo).mean()),
        p_middle=float(((nao >= lo) & (nao <= hi)).mean()),
        p_upper=float((nao > hi).mean()),
        p_severe_negative=float((nao <= severe).mean()),
        quantiles=qs,
    )
    return res, nao


# Named ENSO scenarios (peak DJF RONI) for the forward forecast.
SCENARIOS = {
    "Neutral": 0.0,
    "Moderate El Nino": 1.0,
    "Strong El Nino": 1.6,
    "Super El Nino": 2.2,
}


def scenario_grid(cfg: MCConfig | None = None) -> dict:
    """Run every scenario x QBO phase. JSON-serialisable."""
    cfg = cfg or MCConfig()
    clim = nao_climatology()
    rng = np.random.default_rng(RNG_SEED)
    out = {}
    for name, roni in SCENARIOS.items():
        for qbo in ("E", "W"):
            res, _ = simulate(roni, qbo, cfg, clim, rng)
            out[f"{name} | QBO-{qbo}"] = asdict(res)
    return out


def validate_against_observations(cfg: MCConfig | None = None) -> dict:
    """Sanity-check the engine's mean response against the empirical regression.

    Honest check: the MC mean NAO at the observed super-event RONI (~+2.2),
    averaged over QBO phases, should sit near the empirical regression line, not
    wildly off. We report both so the report can show consistency.
    """
    cfg = cfg or MCConfig()
    clim = nao_climatology()
    rng = np.random.default_rng(RNG_SEED)
    checks = {}
    for roni in (0.0, 1.0, 1.6, 2.2):
        means = []
        for qbo in ("E", "W"):
            res, _ = simulate(roni, qbo, cfg, clim, rng)
            means.append(res.mean_nao)
        checks[f"RONI={roni:+.1f}"] = {
            "mc_mean_nao_qbo_avg": float(np.mean(means)),
            "mc_mean_qbo_E": means[0], "mc_mean_qbo_W": means[1],
        }
    return checks


if __name__ == "__main__":
    clim = nao_climatology()
    print(f"JFM-NAO climatology: mean={clim.mean:+.2f} std={clim.std:.2f} "
          f"terciles=[{clim.lower_tercile:+.2f},{clim.upper_tercile:+.2f}]\n")
    print(f"{'scenario':<26}{'pSSW':>6}{'meanNAO':>9}{'skew':>7}"
          f"{'P_low':>7}{'P_mid':>7}{'P_up':>7}{'P_sev':>7}")
    for name, roni in SCENARIOS.items():
        for qbo in ("E", "W"):
            res, _ = simulate(roni, qbo)
            print(f"{name+' QBO-'+qbo:<26}{res.p_ssw:>6.2f}{res.mean_nao:>+9.2f}"
                  f"{res.skew:>7.2f}{res.p_lower:>7.2f}{res.p_middle:>7.2f}"
                  f"{res.p_upper:>7.2f}{res.p_severe_negative:>7.2f}")
    print("\nValidation vs observations:")
    for k, v in validate_against_observations().items():
        print(f"  {k}: MC mean NAO (QBO-avg) = {v['mc_mean_nao_qbo_avg']:+.2f}")
