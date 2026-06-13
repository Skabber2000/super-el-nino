"""
Global economic & food-security consequences of (super) El Nino.

The continental teleconnections (src/global_teleconnections.py) translate into
real economic damage, concentrated in agriculture, fisheries, hydropower and
food prices -- and amplified by a warming baseline. This module collects the
published macro figures and a commodity/food-security catalogue so the report
can quantify "devastations" beyond the weather itself.

Headline literature (cited in the report):
  * Callahan & Mankin 2023, *Science* -- El Nino persistently depresses growth:
    ~$4.1tn (1982/83) and ~$5.7tn (1997/98) in global income lost in the
    following ~5 yr; ~$84tn projected 21st-century losses under warming;
    tropics hit hardest; downturns persist 5-14 yr.
  * Cashin, Mohaddes & Raissi 2017, *J. Int. Econ.* -- El Nino raises global
    commodity-price inflation ~3-4% over 6-12 months (food the main driver);
    Australia/Indonesia/India/S.Africa/Chile see GDP declines.
  * Ubilava 2017; ECB 2023; BdE 2024 -- ENSO ~ 20% of commodity-price-inflation
    variance since 1963; wheat up to ~25% of price variance ENSO-attributable.
  * World Bank / FAO 2026 outlook -- 61-87% chance of El Nino by mid-2026 into
    2027; rice output could fall 20-50% in parts of S/SE Asia & S. Africa.

All figures are published estimates with wide uncertainty; treat as orders of
magnitude, not point values.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict

# --- Macro income-loss estimates (Callahan & Mankin 2023, trillions USD) ----
GDP_LOSSES_TRILLIONS = {
    "1982/83 event (5-yr loss)": 4.1,
    "1997/98 event (5-yr loss)": 5.7,
}
CENTURY_PROJECTION_TRILLIONS = 84.0     # cumulative 21st-c losses under warming
COMMODITY_INFLATION_PCT = 3.5           # Cashin+ 2017: +~3-4% over 6-12 mo
ENSO_SHARE_COMMODITY_INFLATION_PCT = 20 # Ubilava: ~20% of variance since 1963


@dataclass(frozen=True)
class Commodity:
    name: str
    price_effect: int        # -2..+2  (+ = price up under El Nino)
    confidence: int          # 1..4
    drivers: str             # key producing regions / mechanism


# El Nino tends to RAISE most tropical-ag prices via drought in key exporters.
COMMODITIES = [
    Commodity("Rice", +2, 3, "Drought in India/SE Asia/Indonesia; output -20-50% risk."),
    Commodity("Palm oil", +2, 3, "Indonesia/Malaysia drought (cf. 2015/16 spike)."),
    Commodity("Fishmeal", +2, 3, "Peru anchoveta collapse -> aquaculture-feed shock."),
    Commodity("Sugar", +1, 3, "India & Thailand cane drought."),
    Commodity("Wheat", +1, 2, "E. Australia drought; ~25% of price variance ENSO-linked."),
    Commodity("Coffee (robusta)", +1, 2, "Vietnam/Indonesia/Brazil dryness."),
    Commodity("Cocoa", +1, 1, "West-Africa signal weak/variable."),
    Commodity("Maize", +1, 2, "Southern-Africa failure; mixed in the Americas."),
    Commodity("Soybeans", -1, 2, "Wet S. Brazil/Argentina can BOOST supply (flood risk)."),
    Commodity("Natural gas / power", +1, 2, "Hydropower deficits + cooling demand (drought/heat)."),
]


@dataclass(frozen=True)
class FoodSecurityHotspot:
    region: str
    staple: str
    risk: str                # short description
    confidence: int


HOTSPOTS = [
    FoodSecurityHotspot("Southern Africa", "Maize",
                        "Summer-rains failure -> harvest collapse; 2015/16 left "
                        "tens of millions food-insecure.", 3),
    FoodSecurityHotspot("Horn / East Africa", "Mixed / pasture",
                        "Short-rains flooding then volatility; displacement & "
                        "crop/livestock loss.", 3),
    FoodSecurityHotspot("SE Asia (Indonesia, Philippines)", "Rice",
                        "Drought cuts paddy output -> import dependence & price "
                        "spikes.", 3),
    FoodSecurityHotspot("Central America Dry Corridor", "Maize & coffee",
                        "Drought stresses subsistence maize and coffee belts.", 2),
    FoodSecurityHotspot("India / South Asia", "Rice & wheat",
                        "Monsoon weakening risk -> food inflation, export curbs.", 2),
]

CLIMATE_AMPLIFICATION = (
    "A warming baseline compounds El Nino: the same circulation anomaly now lands "
    "on hotter, thirstier conditions, so droughts and heatwaves break records more "
    "easily, and models project more frequent strong/super events (Cai et al.). The "
    "Callahan & Mankin $84tn century projection already embeds this amplification -- "
    "the economic tail grows as the climate warms."
)


def summary() -> dict:
    return {
        "gdp_losses_tn": GDP_LOSSES_TRILLIONS,
        "century_projection_tn": CENTURY_PROJECTION_TRILLIONS,
        "commodity_inflation_pct": COMMODITY_INFLATION_PCT,
        "enso_share_commodity_inflation_pct": ENSO_SHARE_COMMODITY_INFLATION_PCT,
        "commodities": [asdict(c) for c in COMMODITIES],
        "hotspots": [asdict(h) for h in HOTSPOTS],
        "climate_amplification": CLIMATE_AMPLIFICATION,
    }


if __name__ == "__main__":
    print(f"Callahan-Mankin income losses: {GDP_LOSSES_TRILLIONS}")
    print(f"21st-c projection: ${CENTURY_PROJECTION_TRILLIONS}tn; "
          f"commodity inflation +{COMMODITY_INFLATION_PCT}% (ENSO ~"
          f"{ENSO_SHARE_COMMODITY_INFLATION_PCT}% of variance)\n")
    print(f"{'commodity':<22}{'price':>6}{'conf':>6}  driver")
    for c in COMMODITIES:
        print(f"{c.name:<22}{('+' if c.price_effect>0 else '')+str(c.price_effect):>6}"
              f"{c.confidence:>6}  {c.drivers}")
