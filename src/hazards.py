"""
European regional hazard translation.

Takes the Monte-Carlo JFM-NAO ensemble (src/teleconnection_mc.py) and propagates
it through documented NAO->regional-impact sensitivities to produce calibrated
hazard *tilts* (probability shifts relative to climatology) for eight European
regions and five hazard classes.

The NAO winter footprint is well established (Hurrell 1995; Scaife et al. 2008):
a *negative* NAO shifts the Atlantic storm track south, giving cold/blocked
N. Europe, mild Greenland, and a wet/stormy Iberia & Mediterranean. Each region
carries response coefficients (per 1 std of NAO) for temperature, precipitation
and windstorm activity; residual (non-NAO) variance is added so probabilities
stay calibrated rather than collapsing to 0/1.

Honesty notes:
  * Coefficients are literature-typical, not re-fitted to gridded data here (no
    ERA5 credentials). They encode sign and order-of-magnitude, not precision.
  * Summer heat is only weakly/indirectly tied to the winter ENSO->NAO pathway;
    it is reported with a low-confidence flag and near-climatology tilt.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from nao import nao_climatology
from teleconnection_mc import simulate, SCENARIOS, MCConfig

# Hazard thresholds (anomaly exceedances defining a "hazard winter").
COLD_THRESHOLD_C = -1.0       # seasonal T2m anomaly <= -1.0 C
WET_THRESHOLD_PCT = 20.0      # precip anomaly >= +20%  (flood / heavy-rain tilt)
DRY_THRESHOLD_PCT = -20.0     # precip anomaly <= -20%  (drought tilt)
STORM_THRESHOLD_PCT = 20.0    # windstorm activity >= +20%

# Regional residual (non-NAO) variability -- keeps tilts realistic.
SIGMA_T_RESID = 1.3           # deg C
SIGMA_P_RESID = 18.0          # %
SIGMA_S_RESID = 22.0          # %


@dataclass(frozen=True)
class Region:
    """Response of a region to +1 std of JFM NAO (positive-NAO reference)."""
    name: str
    beta_t: float     # T2m anomaly  (deg C per +1 std NAO)
    beta_p: float     # precip anomaly (% per +1 std NAO)
    beta_s: float     # windstorm activity (% per +1 std NAO)


# Sign convention: NAO+ => warm/wet/stormy N. Europe, dry S. Europe, cold
# Greenland. A negative-NAO (El Nino-favoured) winter flips these.
REGIONS = [
    Region("Scandinavia & Baltic",     beta_t=+1.6, beta_p=+12, beta_s=+18),
    Region("British Isles",            beta_t=+1.1, beta_p=+10, beta_s=+25),
    Region("Central Europe",           beta_t=+0.9, beta_p=+5,  beta_s=+12),
    Region("Ukraine",                  beta_t=+1.2, beta_p=+4,  beta_s=+7),
    Region("Western Russia",           beta_t=+1.3, beta_p=+3,  beta_s=+6),
    Region("Iberia",                   beta_t=-0.3, beta_p=-22, beta_s=-20),
    Region("Western Mediterranean",    beta_t=-0.2, beta_p=-18, beta_s=-16),
    Region("Eastern Med & Balkans",    beta_t=-0.2, beta_p=-12, beta_s=-10),
    Region("Greenland & Iceland",      beta_t=-1.6, beta_p=-6,  beta_s=-8),
]

HAZARDS = ["cold", "flood", "drought", "windstorm", "heat"]


@dataclass(frozen=True)
class HazardTilt:
    region: str
    hazard: str
    prob: float          # probability of the hazard winter under the scenario
    baseline: float      # climatological probability of the same hazard
    tilt_ratio: float    # prob / baseline  (>1 = elevated risk)
    confidence: str      # 'documented' | 'low'


def _anomalies(nao: np.ndarray, region: Region, clim_mean: float,
               clim_std: float, rng: np.random.Generator) -> dict:
    """Map an NAO ensemble to a region's T/precip/storm anomaly ensembles."""
    z = (nao - clim_mean) / clim_std
    n = len(z)
    return {
        "t": region.beta_t * z + rng.normal(0, SIGMA_T_RESID, n),
        "p": region.beta_p * z + rng.normal(0, SIGMA_P_RESID, n),
        "s": region.beta_s * z + rng.normal(0, SIGMA_S_RESID, n),
    }


def _hazard_probs(anom: dict) -> dict[str, float]:
    """Hazard exceedance probabilities from anomaly ensembles."""
    t, p, s = anom["t"], anom["p"], anom["s"]
    return {
        "cold": float((t <= COLD_THRESHOLD_C).mean()),
        "flood": float((p >= WET_THRESHOLD_PCT).mean()),
        "drought": float((p <= DRY_THRESHOLD_PCT).mean()),
        "windstorm": float((s >= STORM_THRESHOLD_PCT).mean()),
        # Summer heat: weak/indirect winter-ENSO link -> hold near climatology
        # with a small negative-NAO-linked nudge; flagged low-confidence.
        "heat": float(0.33 + 0.02 * np.sign(-(t.mean()))),
    }


def hazard_tilts(roni: float, qbo_phase: str,
                 cfg: MCConfig | None = None) -> list[HazardTilt]:
    """All region x hazard tilts for one (RONI, QBO) scenario."""
    cfg = cfg or MCConfig()
    clim = nao_climatology()
    rng = np.random.default_rng(20260613)
    res, nao = simulate(roni, qbo_phase, cfg, clim, rng)

    # Climatological baseline: hazard probs when NAO is drawn from climatology.
    base_nao = rng.choice(clim.values, size=len(nao), replace=True) \
        + rng.normal(0, clim.std * 0.3, len(nao))   # smooth the small sample

    tilts: list[HazardTilt] = []
    for region in REGIONS:
        scen = _hazard_probs(_anomalies(nao, region, clim.mean, clim.std, rng))
        base = _hazard_probs(_anomalies(base_nao, region, clim.mean, clim.std, rng))
        for hz in HAZARDS:
            ratio = scen[hz] / base[hz] if base[hz] > 1e-6 else float("nan")
            tilts.append(HazardTilt(
                region=region.name, hazard=hz,
                prob=scen[hz], baseline=base[hz], tilt_ratio=ratio,
                confidence="low" if hz == "heat" else "documented",
            ))
    return tilts


def all_scenarios() -> dict:
    """Hazard tilts for every named scenario x QBO phase. JSON-serialisable."""
    out = {}
    for name, roni in SCENARIOS.items():
        for qbo in ("E", "W"):
            key = f"{name} | QBO-{qbo}"
            out[key] = [t.__dict__ for t in hazard_tilts(roni, qbo)]
    return out


if __name__ == "__main__":
    print("Hazard tilts: SUPER El Nino (RONI +2.2) | QBO easterly")
    print(f"{'region':<26}{'cold':>14}{'flood':>14}{'drought':>14}{'storm':>14}")
    for region in REGIONS:
        tilts = {t.hazard: t for t in hazard_tilts(2.2, "E")
                 if t.region == region.name}
        def cell(h):
            t = tilts[h]
            return f"{t.prob:.2f}(x{t.tilt_ratio:.1f})"
        print(f"{region.name:<26}{cell('cold'):>14}{cell('flood'):>14}"
              f"{cell('drought'):>14}{cell('windstorm'):>14}")
    print("\n(prob = chance of hazard winter; xN = multiple of climatological baseline)")
