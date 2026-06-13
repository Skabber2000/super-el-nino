"""
Generate the reproducible analysis notebook (no nbformat dependency).

Writes notebooks/SuperElNino_Europe_Simulations.ipynb -- a valid nbformat-4
notebook that reproduces every result and figure in the report by calling the
same src/ modules. Run:  python notebooks/build_notebook.py
"""
from __future__ import annotations

import json
import os

OUT = os.path.join(os.path.dirname(__file__), "SuperElNino_Europe_Simulations.ipynb")


def md(*lines: str) -> dict:
    return {"cell_type": "markdown", "metadata": {},
            "source": [l if l.endswith("\n") else l + "\n" for l in lines][:-1]
            + [lines[-1]]}


def code(*lines: str) -> dict:
    src = [l if l.endswith("\n") else l + "\n" for l in lines]
    if src:
        src[-1] = src[-1].rstrip("\n")
    return {"cell_type": "code", "metadata": {}, "execution_count": None,
            "outputs": [], "source": src}


CELLS = [
    md("# Super El Niño → European Devastations — Reproducible Simulations\n",
       "\n",
       "This notebook reproduces every number and figure in the report using only\n",
       "**no-credential NOAA CPC data**. It is organised as the five-stage pipeline\n",
       "from `docs/LANDSCAPE.md`:\n",
       "\n",
       "1. **ENSO state** — ONI / RONI, classify super events\n",
       "2. **Mediators** — NAO, AO, QBO\n",
       "3. **Empirical signal** — composites, regression, QBO conditioning\n",
       "4. **Monte-Carlo simulation** — the probabilistic forward forecast\n",
       "5. **Hazard tilts** — regional European risk multipliers\n",
       "\n",
       "> **Core caveat:** the El Niño→Europe link is a *late-winter, negative-NAO-\n",
       "> leaning probability shift* — not a deterministic predictor. Everything below\n",
       "> is framed as calibrated probability, verified against climatology."),

    md("## Setup"),
    code("import sys, os\n",
         "sys.path.insert(0, os.path.abspath('../src'))\n",
         "import numpy as np, pandas as pd\n",
         "import matplotlib.pyplot as plt\n",
         "plt.rcParams.update({'figure.facecolor':'white','axes.facecolor':'white',\n",
         "    'axes.grid':True,'grid.color':'#e6e6e6','figure.dpi':110})"),

    md("## 1 · ENSO state (no credentials)\n",
       "Pull the official ONI and the trend-removed RONI; flag very-strong (super)\n",
       "El Niño winters. RONI is the right index in the warming era."),
    code("import enso\n",
         "winters = enso.build_winters()\n",
         "print('super (very strong) El Niño winters:')\n",
         "for w in enso.super_el_nino_winters():\n",
         "    print(f'  {w.winter}  ONI={w.oni_djf:+.2f}  RONI={w.roni_djf}')"),

    md("## 2 · Mediators: NAO, AO, QBO\n",
       "These are the channels the ENSO signal travels through. The JFM-NAO\n",
       "climatology defines the terciles the simulation scores against."),
    code("import nao\n",
         "clim = nao.nao_climatology()\n",
         "print(f'JFM-NAO climatology: mean={clim.mean:+.2f} std={clim.std:.2f}')\n",
         "print(f'terciles: lower={clim.lower_tercile:+.2f} upper={clim.upper_tercile:+.2f}')\n",
         "qbo = nao.qbo_winter_phase()\n",
         "print(f'QBO winters: {len(qbo)} ({(qbo.QBO_PHASE==\"E\").sum()} easterly)')"),

    md("## 3 · The measured signal (empirical, no model)\n",
       "Composites, regression on RONI, and the QBO (Holton–Tan) split. This is the\n",
       "deliberately unflattering ground truth: a tiny, noisy signal."),
    code("import composite as comp\n",
         "A = comp.full_analysis()\n",
         "df = comp.joined_winters()\n",
         "for k in ['Very strong El Nino','Strong El Nino','Moderate El Nino',\n",
         "          'All El Nino','Climatology (all)']:\n",
         "    c = A['composites'][k]\n",
         "    print(f\"{k:<22} n={c['n']:>2}  NAO={c['mean_nao']:+.2f}  \"\n",
         "          f\"90%CI=[{c['ci_lo']:+.2f},{c['ci_hi']:+.2f}]\")\n",
         "r = A['regression_roni']\n",
         "print(f\"\\nNAO ~ RONI: slope={r['slope']:+.3f}/C  r={r['r']:+.2f}  p={r['p_value']:.3f}\")\n",
         "print('QBO split (El Niño):', {k:round(v,2) for k,v in A['qbo'].items() if 'mean' in k})"),
    code("# Regression scatter\n",
         "sub = df.dropna(subset=['enso','NAO_JFM'])\n",
         "fig, ax = plt.subplots(figsize=(7,4.5))\n",
         "ax.scatter(sub.enso, sub.NAO_JFM, color='#7f7f7f', alpha=.7, label='winters')\n",
         "sup = sub[sub.is_super]\n",
         "ax.scatter(sup.enso, sup.NAO_JFM, color='#E8611A', s=80, edgecolor='w',\n",
         "           zorder=5, label='super El Niño')\n",
         "xs = np.linspace(sub.enso.min(), sub.enso.max(), 50)\n",
         "ax.plot(xs, r['slope']*xs + r['intercept'], color='#b2182b', lw=2)\n",
         "ax.axhline(0,color='#888',lw=.8); ax.axvline(0,color='#888',lw=.8)\n",
         "ax.set_xlabel('ENSO index (RONI, °C)'); ax.set_ylabel('JFM NAO')\n",
         "ax.set_title('Weak but real: JFM NAO vs ENSO strength'); ax.legend(); plt.show()"),

    md("## 4 · Monte-Carlo simulation (the forward forecast)\n",
       "The mean is uninformative, so simulate the whole distribution. Each member =\n",
       "tropospheric push + stratospheric SSW branch + internal noise. The SSW\n",
       "probability rises with RONI and easterly QBO; when it fires, the NAO collapses.\n",
       "The result is a **negatively skewed** distribution — a fat cold tail."),
    code("import teleconnection_mc as mc\n",
         "print(f\"{'scenario':<26}{'pSSW':>6}{'meanNAO':>9}{'P_low':>7}{'P_sev':>7}\")\n",
         "for name, roni in mc.SCENARIOS.items():\n",
         "    for q in ('E','W'):\n",
         "        res,_ = mc.simulate(roni, q)\n",
         "        print(f'{name+\" QBO-\"+q:<26}{res.p_ssw:>6.2f}{res.mean_nao:>+9.2f}'\n",
         "              f'{res.p_lower:>7.2f}{res.p_severe_negative:>7.2f}')"),
    code("# Forecast distribution: climatology vs super El Niño\n",
         "rng = np.random.default_rng(mc.RNG_SEED)\n",
         "_, nao_e = mc.simulate(2.2, 'E', clim=clim, rng=rng)\n",
         "_, nao_w = mc.simulate(2.2, 'W', clim=clim, rng=rng)\n",
         "fig, ax = plt.subplots(figsize=(8,4.5)); b=np.linspace(-2.5,2.5,70)\n",
         "ax.hist(clim.values, bins=np.linspace(-2.5,2.5,22), density=True,\n",
         "        color='#7f7f7f', alpha=.35, label='observed climatology')\n",
         "ax.hist(nao_e, bins=b, density=True, histtype='step', color='#2166ac', lw=2,\n",
         "        label='Super El Niño, QBO-E')\n",
         "ax.hist(nao_w, bins=b, density=True, histtype='step', color='#b2182b', lw=2,\n",
         "        label='Super El Niño, QBO-W')\n",
         "for t in (clim.lower_tercile, clim.upper_tercile):\n",
         "    ax.axvline(t, color='#444', ls=':', lw=1.2)\n",
         "ax.set_xlabel('JFM NAO'); ax.set_ylabel('density')\n",
         "ax.set_title('MC forecast: mean barely moves, cold tail fattens')\n",
         "ax.legend(); plt.show()"),

    md("## 5 · European hazard tilts\n",
       "Propagate the NAO ensemble through documented regional NAO sensitivities to\n",
       "get hazard probability multipliers vs climatology. The negative-NAO dipole:\n",
       "cold/dry north, wet/stormy south."),
    code("import hazards as hz\n",
         "tilts = hz.hazard_tilts(2.2, 'E')\n",
         "regions = [r.name for r in hz.REGIONS]\n",
         "hazs = ['cold','flood','drought','windstorm']\n",
         "lut = {(t.region,t.hazard):t.tilt_ratio for t in tilts}\n",
         "M = np.array([[lut[(rg,h)] for h in hazs] for rg in regions])\n",
         "fig, ax = plt.subplots(figsize=(8,5))\n",
         "im = ax.imshow(M, cmap='RdBu_r', vmin=0.4, vmax=1.6, aspect='auto')\n",
         "ax.set_xticks(range(len(hazs))); ax.set_xticklabels([h.capitalize() for h in hazs])\n",
         "ax.set_yticks(range(len(regions))); ax.set_yticklabels(regions)\n",
         "for i in range(len(regions)):\n",
         "    for j in range(len(hazs)):\n",
         "        ax.text(j,i,f'{M[i,j]:.1f}x',ha='center',va='center')\n",
         "fig.colorbar(im, ax=ax, label='hazard prob / climatology')\n",
         "ax.set_title('Super El Niño + easterly QBO: European hazard tilt'); plt.show()"),

    md("## Conclusions\n",
       "* The **mean** super-El-Niño European winter is near-climatology — a point\n",
       "  forecast is useless (and the n=3 observed composite is even slightly *positive*).\n",
       "* The **risk lives in the distribution shape**: a super El Niño roughly doubles\n",
       "  the odds of a negative-NAO winter and the severe-cold tail, peaking under\n",
       "  easterly QBO.\n",
       "* **Hazard footprint:** cold & dry N/Central Europe; wet & stormy Iberia &\n",
       "  Mediterranean; mild Greenland.\n",
       "* Use as a **readiness signal**, not a warning. Next skill gains come from real-\n",
       "  time vortex/SSW forecasts and C3S seasonal ensembles (`docs/LANDSCAPE.md`).")
]


def main() -> None:
    nb = {
        "cells": CELLS,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python",
                           "name": "python3"},
            "language_info": {"name": "python", "version": "3.11"},
        },
        "nbformat": 4, "nbformat_minor": 5,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(nb, f, indent=1)
    print("Wrote", os.path.abspath(OUT), f"({len(CELLS)} cells)")


if __name__ == "__main__":
    main()
