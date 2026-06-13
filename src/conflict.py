"""
Conflict-impact analysis: super El Nino x the Russia-Ukraine war x WW3 escalation.

This module fuses the climate findings in this project (esp. the Ukraine cold-
winter tilt, hazards.py, and the global economic/commodity consequences,
economy.py) with the escalation framework of the WW3 strategic-assessment KB
(C:\\Projects\\WW3): theater risk scores, scenario probabilities, cross-theater
coupling, and "threat-multiplier" logic.

Two questions are answered, both as *second-order* assessments (climate modulates
the margins; it does not determine war outcomes):

  A. Does a super-El-Nino winter's footprint favour Russia or Ukraine?
  B. Does a super El Nino raise the risk of broader (WW3) escalation?

Empirical anchor for (B): Hsiang, Meng & Cane 2011 (Nature 476:438-441) -- the
probability of new civil-conflict onset across the affected tropics ~doubles in
El Nino years vs La Nina, and ENSO is implicated in ~21% of civil conflicts since
1950. El Nino is therefore a documented conflict *threat multiplier* -- but for
intrastate/localized conflict, not a trigger of great-power war.

Convention: tilt > 0 favours RUSSIA, tilt < 0 favours UKRAINE (range -2..+2);
confidence 1 (low) .. 3 (high). All figures are analytical estimates, clearly
second-order, not KB-derived point values.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict

CONF = {1: "low", 2: "medium", 3: "high"}

# WW3 KB context (as digested 2026-06): the war is a high-tempo, static "drone
# war"; protracted-attrition is the ~50% baseline; Russia holds grinding
# offensive pressure (Pokrovsk); energy-infrastructure targeting is doctrine;
# Ukrainian air-defence competes with Middle-East demand; Western support is
# eroding. Theater risk (KB 0-5 scale): Ukraine ~3.6, Middle East ~3.9.
KB_CONTEXT = {
    "ukraine_theater_risk": 3.6,
    "mideast_theater_risk": 3.9,
    "attrition_baseline_pct": 50,
    "posture": "high-tempo static drone war; no diplomatic breakthrough (mid-2026)",
}
HSIANG = {
    "citation": "Hsiang, Meng & Cane 2011, Nature 476:438-441",
    "onset_multiplier_el_nino_vs_la_nina": 2.0,
    "share_civil_conflicts_since_1950_pct": 21,
}


# --------------------------------------------------------------------------- #
# A. Russia-Ukraine balance
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class WarFactor:
    factor: str
    tilt: int                 # -2..+2  (+ favours Russia, - favours Ukraine)
    confidence: int           # 1..3
    mechanism: str


RU_UA_FACTORS = [
    WarFactor("Civilian energy & heating pressure", +2, 3,
              "A colder Ukrainian winter (cold-winter odds ~x1.5) amplifies "
              "Russia's energy-grid strike campaign -> greater civilian hardship "
              "and pressure on Kyiv. KB lists 'cuts off energy' as doctrine."),
    WarFactor("Russian hydrocarbon revenue", +1, 2,
              "El Nino lifts gas/energy prices (hydropower deficits, cooling "
              "demand) -> more export revenue funding the Russian war economy."),
    WarFactor("Grain export-revenue asymmetry", +1, 2,
              "El Nino raises wheat prices; Russia (No.1 exporter) ships "
              "unimpeded while Ukraine's exports are Black-Sea-constrained."),
    WarFactor("Battlefield ground trafficability", 0, 2,
              "Hard-frozen ground (vs rasputitsa mud) aids whichever side "
              "manoeuvres -> direction-neutral given the static front."),
    WarFactor("Western air-defence / munitions bandwidth", +1, 2,
              "Global El Nino stress + cross-theater demand (KB 'air-defence "
              "triage') dilute Western industrial/fiscal bandwidth for Ukraine."),
    WarFactor("Ukraine winter-wheat / agriculture", +1, 1,
              "Mild drought tilt + hard freeze can stress Ukraine's export "
              "agriculture more than Russia's larger, diversified base."),
    WarFactor("European resolve / sanctions", -1, 2,
              "A cold European winter reinforces the political case to sustain "
              "diversification away from Russian energy -> favours Ukraine."),
    WarFactor("US energy & support bandwidth", -1, 1,
              "El Nino's milder North-American winter (high-confidence) eases US "
              "energy markets, marginally freeing bandwidth for support."),
]


def ru_ua_balance() -> dict:
    raw = sum(f.tilt for f in RU_UA_FACTORS)
    weighted = sum(f.tilt * f.confidence for f in RU_UA_FACTORS)
    wsum = sum(abs(f.tilt) * f.confidence for f in RU_UA_FACTORS) or 1
    score = weighted / wsum                    # -1 (Ukraine) .. +1 (Russia)
    if score > 0.15:
        verdict = "modest net advantage: RUSSIA"
    elif score < -0.15:
        verdict = "modest net advantage: UKRAINE"
    else:
        verdict = "net neutral / a wash"
    return {
        "factors": [asdict(f) for f in RU_UA_FACTORS],
        "raw_tilt_sum": raw,
        "confidence_weighted_score": round(score, 3),
        "verdict": verdict,
        "favours_russia": [f.factor for f in RU_UA_FACTORS if f.tilt > 0],
        "favours_ukraine": [f.factor for f in RU_UA_FACTORS if f.tilt < 0],
    }


# --------------------------------------------------------------------------- #
# B. WW3 escalation risk (threat-multiplier across KB theaters)
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class TheaterRisk:
    theater: str
    baseline_risk: float      # KB 0-5 scale (illustrative)
    el_nino_delta: float      # estimated uplift from super El Nino
    confidence: int
    mechanism: str


THEATERS = [
    TheaterRisk("Africa (Sahel / Horn / Southern)", 2.6, +0.6, 3,
                "Strongest threat-multiplier: drought & food-price shocks raise "
                "intrastate-conflict onset (Hsiang ~2x in affected tropics)."),
    TheaterRisk("Middle East", 3.9, +0.3, 2,
                "Food/energy price shocks + water stress on already-high tension; "
                "cross-theater coupling with the Iran/Gulf crisis."),
    TheaterRisk("Russia-Ukraine / East Europe", 3.6, +0.2, 2,
                "Winter energy leverage + commodity-revenue effects; modulates "
                "endurance, not the great-power baseline."),
    TheaterRisk("Indo-Pacific", 3.0, +0.2, 1,
                "Drought/food stress (China, SE Asia) and price transmission; "
                "great-power triggers (Taiwan) are decision-driven, not weather."),
    TheaterRisk("Latin America / Caribbean", 2.0, +0.3, 2,
                "Andean/Central-American drought & flooding -> migration and "
                "instability pressure."),
]


def escalation_assessment() -> dict:
    theaters = [asdict(t) for t in THEATERS]
    # Net verdict: meaningful uplift to localized/intrastate conflict and global
    # strain; marginal, indirect uplift to great-power escalation.
    return {
        "hsiang": HSIANG,
        "theaters": theaters,
        "intrastate_risk": "elevated (onset rate up to ~2x in teleconnected tropics)",
        "greatpower_risk": "marginal / indirect (decision-driven pathways, not weather)",
        "verdict": ("Super El Nino is a credible THREAT MULTIPLIER for localized "
                    "and intrastate conflict and for simultaneous multi-theater "
                    "economic strain (a polycrisis the KB treats as escalation-"
                    "conducive via bandwidth dilution and resource competition). "
                    "It is NOT a credible independent trigger of great-power / "
                    "nuclear WW3 escalation, which remains decision-driven."),
        "confidence": "medium (climate is second-order; outcomes dominated by "
                      "manpower, Western support, attrition and political choice)",
    }


def summary() -> dict:
    return {"kb_context": KB_CONTEXT, "ru_ua": ru_ua_balance(),
            "escalation": escalation_assessment()}


if __name__ == "__main__":
    b = ru_ua_balance()
    print(f"RU-UA balance: {b['verdict']} (score {b['confidence_weighted_score']:+.2f}; "
          f"raw tilt {b['raw_tilt_sum']:+d})")
    for f in RU_UA_FACTORS:
        side = "RU" if f.tilt > 0 else ("UA" if f.tilt < 0 else "neutral")
        print(f"  {f.tilt:+d} [{CONF[f.confidence]:<6}] {side:<7} {f.factor}")
    e = escalation_assessment()
    print(f"\nWW3 escalation: intrastate={e['intrastate_risk']}")
    print(f"  great-power={e['greatpower_risk']}")
    for t in THEATERS:
        print(f"  {t.theater:<34} {t.baseline_risk:.1f} -> "
              f"{t.baseline_risk + t.el_nino_delta:.1f}  (+{t.el_nino_delta})")
