"""
Global El Nino teleconnections -- the other continents.

Europe (the focus of this project) is the *hard* case: a weak, late-winter,
probability-shift signal. By contrast El Nino's impacts on the tropics and the
Southern Hemisphere are among the most robust seasonal-climate signals known.
This module catalogues the canonical El Nino impacts by continent/region with an
explicit **confidence** rating, so the report can make the honest comparison:
the same phenomenon that only *tilts the odds* over Europe reliably *drives*
drought in eastern Australia and southern Africa, flooding in coastal Peru and
East Africa, and drought across the Maritime Continent.

These are literature-established directions and confidences (Ropelewski & Halpert
1987; Mason & Goddard 2001; NOAA/IRI ENSO impact maps), not re-fitted here --
they encode sign, magnitude class and reliability, deliberately qualitative.
Season is DJF unless noted.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict

HAZARDS = ["drought", "flood", "heat", "cold", "storm"]
CONFIDENCE = {1: "low", 2: "medium", 3: "high", 4: "very high"}


@dataclass(frozen=True)
class TeleRegion:
    continent: str
    name: str
    season: str
    confidence: int                 # 1..4
    impacts: dict                   # hazard -> level in [-2..+2] (+ = elevated)
    mechanism: str


# +2 strong elevation, +1 elevation, 0 none, -1 suppression, -2 strong suppression
CATALOG = [
    # --- North America ---
    TeleRegion("North America", "US Gulf Coast & Southeast", "DJF", 3,
               {"drought": -1, "flood": +2, "heat": -1, "cold": -1, "storm": +1},
               "Strengthened subtropical jet -> wetter, stormier southern tier."),
    TeleRegion("North America", "US Pacific NW & N. Rockies", "DJF", 2,
               {"drought": +1, "flood": -1, "heat": +1, "cold": -1, "storm": -1},
               "Amplified ridge -> warmer, drier Northwest."),
    TeleRegion("North America", "Canada & northern US", "DJF", 3,
               {"drought": +1, "flood": 0, "heat": +2, "cold": -2, "storm": 0},
               "Reliably milder-than-normal northern winters."),
    TeleRegion("North America", "California & Southwest", "DJF", 2,
               {"drought": -1, "flood": +1, "heat": 0, "cold": 0, "storm": +1},
               "Southward storm track can wet the SW (event-dependent)."),
    # --- South America ---
    TeleRegion("South America", "Coastal Peru & Ecuador", "DJF", 3,
               {"drought": -2, "flood": +2, "heat": +1, "cold": 0, "storm": +1},
               "Warm coastal SST -> torrential rain & flooding (the original El Nino)."),
    TeleRegion("South America", "S. Brazil, Uruguay, NE Argentina", "DJF", 3,
               {"drought": -1, "flood": +2, "heat": 0, "cold": 0, "storm": +1},
               "Enhanced subtropical moisture flux -> wet spring/summer."),
    TeleRegion("South America", "Amazonia & NE Brazil (Nordeste)", "DJF", 3,
               {"drought": +2, "flood": -1, "heat": +1, "cold": 0, "storm": 0},
               "Eastward Walker-cell shift -> suppressed convection, drought."),
    # --- Australia & Maritime Continent ---
    TeleRegion("Australia / Maritime", "Eastern Australia", "DJF", 4,
               {"drought": +2, "flood": -2, "heat": +2, "cold": 0, "storm": -1},
               "Walker-cell shift east -> drought/heat/bushfire; strongest global signal."),
    TeleRegion("Australia / Maritime", "Indonesia, Philippines, New Guinea", "DJF", 3,
               {"drought": +2, "flood": -1, "heat": +1, "cold": 0, "storm": -1},
               "Suppressed convection over the Maritime Continent."),
    # --- Asia ---
    TeleRegion("Asia", "India (SW monsoon)", "JJAS (developing yr)", 2,
               {"drought": +1, "flood": -1, "heat": +1, "cold": 0, "storm": 0},
               "Developing-El-Nino summers tend to weaken the monsoon (IOD-modulated)."),
    TeleRegion("Asia", "Mainland Southeast Asia", "DJF", 2,
               {"drought": +1, "flood": -1, "heat": +1, "cold": 0, "storm": 0},
               "Drier dry-season across Indochina."),
    TeleRegion("Asia", "Japan & Korea", "DJF", 2,
               {"drought": 0, "flood": 0, "heat": +1, "cold": -1, "storm": 0},
               "Tendency toward milder winters."),
    # --- Africa ---
    TeleRegion("Africa", "Southern Africa", "DJF", 3,
               {"drought": +2, "flood": -1, "heat": +2, "cold": 0, "storm": 0},
               "Summer-rains failure -> drought & heat; major food-security impact."),
    TeleRegion("Africa", "East Africa (short rains)", "OND", 3,
               {"drought": -2, "flood": +2, "heat": 0, "cold": 0, "storm": 0},
               "Enhanced OND short rains -> flooding (often with positive IOD)."),
    TeleRegion("Africa", "Sahel & West Africa", "JAS", 1,
               {"drought": +1, "flood": 0, "heat": +1, "cold": 0, "storm": 0},
               "Weak, variable signal."),
    # --- Europe (for contrast: this report's focus) ---
    TeleRegion("Europe", "N & Central Europe (late winter)", "JFM", 1,
               {"drought": +1, "flood": -1, "heat": -1, "cold": +1, "storm": -1},
               "Negative-NAO-leaning probability shift; low signal-to-noise."),
    TeleRegion("Europe", "Iberia & Mediterranean", "JFM", 2,
               {"drought": -1, "flood": +1, "heat": 0, "cold": 0, "storm": +1},
               "Wetter/stormier south under the displaced storm track."),
]


def catalog() -> list[dict]:
    return [asdict(r) for r in CATALOG]


def confidence_contrast() -> dict:
    """Headline contrast: confidence by region, Europe vs the rest."""
    euro = [r for r in CATALOG if r.continent == "Europe"]
    other = [r for r in CATALOG if r.continent != "Europe"]
    high = [r.name for r in other if r.confidence >= 3]
    return {
        "europe_max_confidence": CONFIDENCE[max(r.confidence for r in euro)],
        "n_high_confidence_elsewhere": len(high),
        "high_confidence_regions": high,
        "n_regions": len(CATALOG),
        "n_continents": len({r.continent for r in CATALOG}),
    }


def summary() -> dict:
    return {"catalog": catalog(), "contrast": confidence_contrast()}


if __name__ == "__main__":
    c = confidence_contrast()
    print(f"{c['n_regions']} regions across {c['n_continents']} continents.")
    print(f"Europe's best confidence: {c['europe_max_confidence']}.")
    print(f"High/very-high-confidence regions elsewhere: "
          f"{c['n_high_confidence_elsewhere']}")
    print(f"{'continent':<22}{'region':<34}{'conf':<11}dominant impact")
    for r in CATALOG:
        dom = max(r.impacts.items(), key=lambda kv: kv[1])
        sign = "+" if dom[1] > 0 else ""
        print(f"{r.continent:<22}{r.name:<34}{CONFIDENCE[r.confidence]:<11}"
              f"{dom[0]} ({sign}{dom[1]})")
