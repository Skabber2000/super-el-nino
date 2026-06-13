"""
Orchestrator: run the full Super El Nino -> Europe simulation pipeline and
persist results.

Produces:
  * data/results.json  -- all numerical results (composites, regression, MC
                          scenario grid, hazard tilts, validation)
  * data/figs/*.png     -- every report figure (via figures.generate_all)

Run:  python src/run_report.py
"""
from __future__ import annotations

import datetime as _dt
import json
import os

import composite as comp
import teleconnection_mc as mc
import hazards as hz
import precursors as pre
import satellite as sat
import global_teleconnections as gt
import economy as econ
import conflict as conf
import figures as figs
from enso import super_el_nino_winters

OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))


def build_results() -> dict:
    analysis = comp.full_analysis()
    grid = mc.scenario_grid()
    return {
        "generated_utc": _dt.datetime.now(_dt.timezone.utc).strftime(
            "%Y-%m-%d %H:%M UTC"),
        "config": {
            "mc": mc.MCConfig().__dict__,
            "hazard_thresholds": {
                "cold_C": hz.COLD_THRESHOLD_C, "wet_pct": hz.WET_THRESHOLD_PCT,
                "dry_pct": hz.DRY_THRESHOLD_PCT, "storm_pct": hz.STORM_THRESHOLD_PCT,
            },
        },
        "super_events": [w.winter for w in super_el_nino_winters()],
        "precursors": pre.summary(),
        "satellite": sat.summary(),
        "global_teleconnections": gt.summary(),
        "economy": econ.summary(),
        "conflict": conf.summary(),
        "empirical": analysis,
        "mc_scenarios": grid,
        "mc_validation": mc.validate_against_observations(),
        "hazard_tilts": hz.all_scenarios(),
    }


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    print("[1/3] empirical analysis + MC scenarios ...")
    results = build_results()
    print("[2/3] writing data/results.json ...")
    with open(os.path.join(OUT, "results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print("[3/3] generating figures ...")
    paths = figs.generate_all(results["empirical"], results["mc_scenarios"])
    results["figures"] = {k: os.path.relpath(v, OUT) for k, v in paths.items()}
    with open(os.path.join(OUT, "results.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)

    sup = results["mc_scenarios"]["Super El Nino | QBO-E"]
    print("\n=== headline (Super El Nino, easterly QBO) ===")
    print(f"  P(SSW)            = {sup['p_ssw']:.2f}")
    print(f"  mean JFM NAO      = {sup['mean_nao']:+.2f}")
    print(f"  P(lower tercile)  = {sup['p_lower']:.2f}  (climatology 0.33)")
    print(f"  P(severe -NAO)    = {sup['p_severe_negative']:.2f}  (climatology 0.10)")
    print(f"\nWrote {OUT}\\results.json and {len(paths)} figures.")


if __name__ == "__main__":
    main()
