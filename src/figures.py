"""
Figure generation for the Super El Nino -> Europe report (light theme).

Every figure is saved to data/figs/*.png at 150 dpi on a white background.
Each function is self-contained and returns the output path so run_report.py
can collect them. No interactive backend.
"""
from __future__ import annotations

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import composite as comp
import teleconnection_mc as mc
import hazards as hz
import precursors as pre
import satellite as sat
import global_teleconnections as gt
import economy as econ
import conflict as conf
from nao import nao_climatology

# ---- light theme -------------------------------------------------------------
plt.rcParams.update({
    "figure.facecolor": "white", "axes.facecolor": "white",
    "savefig.facecolor": "white", "axes.edgecolor": "#444444",
    "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.8,
    "axes.axisbelow": True, "font.size": 11, "axes.titlesize": 13,
    "axes.titleweight": "bold", "figure.dpi": 150,
})
C_COLD = "#2166ac"; C_WARM = "#b2182b"; C_NEU = "#7f7f7f"
C_EN = "#d6604d"; C_LN = "#4393c3"; C_ACCENT = "#E8611A"
FIGDIR = os.path.join(os.path.dirname(__file__), "..", "data", "figs")


def _save(fig, name: str) -> str:
    os.makedirs(FIGDIR, exist_ok=True)
    path = os.path.abspath(os.path.join(FIGDIR, name))
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return path


# --------------------------------------------------------------------------- #
def fig_enso_history(df) -> str:
    """ONI & RONI DJF time series with super-event markers."""
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.axhspan(2.0, df["oni_djf"].max() + 0.3, color="#fde0dd", zorder=0,
               label="very strong (>=+2.0)")
    ax.plot(df["djf_year"], df["oni_djf"], color=C_WARM, lw=1.5, label="ONI (DJF)")
    rdf = df.dropna(subset=["roni_djf"])
    ax.plot(rdf["djf_year"], rdf["roni_djf"], color="#1a1a2e", lw=1.5,
            ls="--", label="RONI (DJF)")
    sup = df[df["is_super"]]
    ax.scatter(sup["djf_year"], sup["oni_djf"], color=C_ACCENT, s=70, zorder=5,
               edgecolor="white", label="super El Nino")
    for _, r in sup.iterrows():
        ax.annotate(r["winter"], (r["djf_year"], r["oni_djf"]),
                    textcoords="offset points", xytext=(0, 8), ha="center",
                    fontsize=8, color=C_ACCENT)
    ax.axhline(0, color="#888", lw=0.8)
    ax.set_xlabel("winter (January year)"); ax.set_ylabel("DJF SST anomaly (degC)")
    ax.set_title("ENSO history: ONI vs RONI, with very-strong (super) El Nino winters")
    ax.legend(loc="upper left", fontsize=9, framealpha=0.9)
    return _save(fig, "01_enso_history.png")


def fig_composites(analysis: dict) -> str:
    """JFM-NAO composites by ENSO category with 90% bootstrap CIs."""
    order = ["Strong+ La Nina (<=-1.5)", "All La Nina", "Neutral",
             "Weak El Nino", "Moderate El Nino", "Strong El Nino",
             "Very strong El Nino", "All El Nino"]
    comps = analysis["composites"]
    rows = [(k, comps[k]) for k in order if k in comps]
    labels = [f"{k}\n(n={c['n']})" for k, c in rows]
    means = [c["mean_nao"] for _, c in rows]
    los = [c["mean_nao"] - c["ci_lo"] for _, c in rows]
    his = [c["ci_hi"] - c["mean_nao"] for _, c in rows]
    clim = comps["Climatology (all)"]["mean_nao"]
    colors = [C_LN if "La Nina" in k else (C_EN if "El Nino" in k else C_NEU)
              for k, _ in rows]

    fig, ax = plt.subplots(figsize=(10, 4.6))
    x = np.arange(len(rows))
    ax.bar(x, means, color=colors, edgecolor="#333", alpha=0.9)
    ax.errorbar(x, means, yerr=[los, his], fmt="none", ecolor="#222",
                capsize=4, lw=1.2)
    ax.axhline(clim, color=C_ACCENT, ls="--", lw=1.4,
               label=f"climatology ({clim:+.2f})")
    ax.axhline(0, color="#888", lw=0.8)
    ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=8, rotation=15, ha="right")
    ax.set_ylabel("mean JFM NAO"); ax.legend(fontsize=9)
    ax.set_title("Observed JFM-NAO composites by ENSO category (90% bootstrap CI)")
    return _save(fig, "02_composites.png")


def fig_regression(df, reg: dict) -> str:
    """Scatter of JFM NAO vs RONI with OLS fit; super events highlighted."""
    sub = df.dropna(subset=["enso", "NAO_JFM"])
    fig, ax = plt.subplots(figsize=(7.5, 5))
    ax.scatter(sub["enso"], sub["NAO_JFM"], color=C_NEU, s=28, alpha=0.7,
               label="winters 1950-2026")
    sup = sub[sub["is_super"]]
    ax.scatter(sup["enso"], sup["NAO_JFM"], color=C_ACCENT, s=90, zorder=5,
               edgecolor="white", label="super El Nino")
    xs = np.linspace(sub["enso"].min(), sub["enso"].max(), 50)
    ax.plot(xs, reg["slope"] * xs + reg["intercept"], color=C_WARM, lw=2,
            label=f"OLS: slope={reg['slope']:+.3f}/degC\n"
                  f"r={reg['r']:+.2f}, p={reg['p_value']:.3f}")
    ax.axhline(0, color="#888", lw=0.8); ax.axvline(0, color="#888", lw=0.8)
    ax.set_xlabel("ENSO index (RONI where available, degC)")
    ax.set_ylabel("JFM NAO")
    ax.set_title("Weak but real: JFM NAO regressed on ENSO strength")
    ax.legend(fontsize=9, loc="upper right")
    return _save(fig, "03_regression.png")


def fig_qbo(analysis: dict) -> str:
    """El Nino JFM-NAO split by QBO phase (Holton-Tan)."""
    q = analysis["qbo"]
    fig, ax = plt.subplots(figsize=(6, 4.5))
    cats = [f"QBO easterly\n(n={q['el_nino_qbo_E_n']})",
            f"QBO westerly\n(n={q['el_nino_qbo_W_n']})"]
    vals = [q["el_nino_qbo_E_mean"], q["el_nino_qbo_W_mean"]]
    ax.bar(cats, vals, color=[C_COLD, C_WARM], edgecolor="#333", alpha=0.9)
    ax.axhline(0, color="#888", lw=0.8)
    ax.set_ylabel("mean JFM NAO (El Nino winters)")
    ax.set_title("Holton-Tan: El Nino winters lean more\nnegative-NAO under easterly QBO")
    for i, v in enumerate(vals):
        ax.text(i, v + (0.03 if v >= 0 else -0.06), f"{v:+.2f}", ha="center",
                fontweight="bold")
    return _save(fig, "04_qbo_conditioning.png")


def fig_mc_distributions() -> str:
    """MC NAO distributions: climatology vs super El Nino (both QBO phases)."""
    clim = nao_climatology()
    rng = np.random.default_rng(mc.RNG_SEED)
    _, nao_e = mc.simulate(2.2, "E", clim=clim, rng=rng)
    _, nao_w = mc.simulate(2.2, "W", clim=clim, rng=rng)
    fig, ax = plt.subplots(figsize=(9, 5))
    bins = np.linspace(-2.5, 2.5, 70)
    ax.hist(clim.values, bins=np.linspace(-2.5, 2.5, 22), density=True,
            color=C_NEU, alpha=0.35, label="observed climatology (1951-)")
    ax.hist(nao_e, bins=bins, density=True, histtype="step", color=C_COLD,
            lw=2, label="MC: Super El Nino, QBO-E")
    ax.hist(nao_w, bins=bins, density=True, histtype="step", color=C_WARM,
            lw=2, label="MC: Super El Nino, QBO-W")
    ax.axvline(clim.lower_tercile, color="#444", ls=":", lw=1.2)
    ax.axvline(clim.upper_tercile, color="#444", ls=":", lw=1.2)
    ax.text(clim.lower_tercile - 0.05, ax.get_ylim()[1] * 0.92, "lower\ntercile",
            ha="right", fontsize=8, color="#444")
    ax.set_xlabel("JFM NAO"); ax.set_ylabel("probability density")
    ax.set_title("Monte-Carlo forecast distribution: the mean barely moves,\n"
                 "but the negative-NAO (cold) tail fattens")
    ax.legend(fontsize=9)
    return _save(fig, "05_mc_distributions.png")


def fig_tercile_bars(grid: dict) -> str:
    """Tercile probabilities across scenarios (QBO-E)."""
    keys = [f"{s} | QBO-E" for s in mc.SCENARIOS]
    lower = [grid[k]["p_lower"] for k in keys]
    mid = [grid[k]["p_middle"] for k in keys]
    upper = [grid[k]["p_upper"] for k in keys]
    labels = [s for s in mc.SCENARIOS]
    x = np.arange(len(labels))
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    ax.bar(x, lower, color=C_COLD, label="lower tercile (negative NAO / cold)")
    ax.bar(x, mid, bottom=lower, color="#cccccc", label="middle")
    ax.bar(x, upper, bottom=np.array(lower) + np.array(mid), color=C_WARM,
           label="upper tercile (positive NAO / mild)")
    ax.axhline(1 / 3, color="#222", ls="--", lw=1, label="climatology (1/3)")
    ax.axhline(2 / 3, color="#222", ls="--", lw=1)
    ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=9)
    ax.set_ylabel("probability"); ax.set_ylim(0, 1)
    ax.set_title("JFM-NAO tercile probabilities by ENSO scenario (easterly QBO)")
    ax.legend(fontsize=8, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.12))
    return _save(fig, "06_tercile_bars.png")


def fig_ssw_tail() -> str:
    """SSW probability and severe-cold-tail risk vs RONI, by QBO phase."""
    ronis = np.linspace(0, 2.4, 25)
    clim = nao_climatology()
    out = {"E": ([], []), "W": ([], [])}
    rng = np.random.default_rng(mc.RNG_SEED)
    for q in ("E", "W"):
        for r in ronis:
            res, _ = mc.simulate(float(r), q, clim=clim, rng=rng)
            out[q][0].append(res.p_ssw); out[q][1].append(res.p_severe_negative)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.2))
    a1.plot(ronis, out["E"][0], color=C_COLD, lw=2, label="QBO easterly")
    a1.plot(ronis, out["W"][0], color=C_WARM, lw=2, label="QBO westerly")
    a1.set_title("P(sudden stratospheric warming)")
    a1.set_xlabel("peak DJF RONI (degC)"); a1.set_ylabel("probability"); a1.legend()
    a2.plot(ronis, out["E"][1], color=C_COLD, lw=2, label="QBO easterly")
    a2.plot(ronis, out["W"][1], color=C_WARM, lw=2, label="QBO westerly")
    a2.axhline(0.10, color="#222", ls="--", lw=1, label="climatology (0.10)")
    a2.set_title("P(severe negative-NAO winter)")
    a2.set_xlabel("peak DJF RONI (degC)"); a2.set_ylabel("probability"); a2.legend()
    return _save(fig, "07_ssw_tail.png")


def fig_hazard_heatmap() -> str:
    """Region x hazard tilt-ratio heatmap for Super El Nino, QBO-E."""
    tilts = hz.hazard_tilts(2.2, "E")
    regions = [r.name for r in hz.REGIONS]
    hazards = ["cold", "flood", "drought", "windstorm", "heat"]
    M = np.full((len(regions), len(hazards)), np.nan)
    lut = {(t.region, t.hazard): t.tilt_ratio for t in tilts}
    for i, rg in enumerate(regions):
        for j, h in enumerate(hazards):
            M[i, j] = lut[(rg, h)]
    fig, ax = plt.subplots(figsize=(8.5, 5.5))
    im = ax.imshow(M, cmap="RdBu_r", vmin=0.4, vmax=1.6, aspect="auto")
    ax.set_xticks(range(len(hazards)))
    ax.set_xticklabels([h.capitalize() for h in hazards])
    ax.set_yticks(range(len(regions))); ax.set_yticklabels(regions)
    for i in range(len(regions)):
        for j in range(len(hazards)):
            ax.text(j, i, f"{M[i, j]:.1f}x", ha="center", va="center",
                    fontsize=9, color="#111")
    cb = fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    cb.set_label("hazard probability / climatology")
    ax.set_title("Super El Nino (RONI +2.2) | easterly QBO:\n"
                 "European winter hazard tilt vs climatology")
    return _save(fig, "08_hazard_heatmap.png")


def fig_precursors() -> str:
    """WWV->ENSO lead-lag (left) and WWV vs ONI time series (right)."""
    ll = pre.lead_lag_wwv_oni()
    w = pre.wwv_anomaly()
    o = pre.oni_monthly()
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11.5, 4.3))

    a1.plot(ll.lags_months, ll.corr, color="#1a1a2e", lw=2)
    a1.axvline(ll.peak_lag, color=C_ACCENT, lw=1.5, ls="--")
    a1.scatter([ll.peak_lag], [ll.peak_corr], color=C_ACCENT, s=70, zorder=5,
               edgecolor="white")
    a1.axvline(0, color="#888", lw=0.8)
    a1.annotate(f"peak r={ll.peak_corr:+.2f}\n@ +{ll.peak_lag} mo lead",
                (ll.peak_lag, ll.peak_corr), textcoords="offset points",
                xytext=(8, -28), fontsize=9, color=C_ACCENT, fontweight="bold")
    a1.set_xlabel("lag (months)   +ve = WWV leads ENSO")
    a1.set_ylabel("correlation WWV(t) vs ONI(t+lag)")
    a1.set_title("Warm Water Volume leads ENSO\n(recharge oscillator)")

    yr = w[w.date.dt.year >= 2010]
    yro = o[o.date.dt.year >= 2010]
    a2.fill_between(yr.date, yr.z, 0, where=(yr.z > 0), color="#d6604d", alpha=.35)
    a2.fill_between(yr.date, yr.z, 0, where=(yr.z <= 0), color="#4393c3", alpha=.35)
    a2.plot(yr.date, yr.z, color=C_WARM, lw=1.6, label="WWV anomaly (z)")
    a2b = a2.twinx()
    a2b.plot(yro.date, yro.oni, color="#1a1a2e", lw=1.4, ls="--", label="ONI (degC)")
    a2.axhline(0, color="#888", lw=0.8)
    a2.set_ylabel("WWV anomaly (std)"); a2b.set_ylabel("ONI (degC)")
    a2.set_title("Equatorial-Pacific recharge vs ENSO, 2010-now")
    l1, lb1 = a2.get_legend_handles_labels()
    l2, lb2 = a2b.get_legend_handles_labels()
    a2.legend(l1 + l2, lb1 + lb2, fontsize=8, loc="upper left")
    return _save(fig, "09_precursors_wwv.png")


def _sst_map(ax, g, title: str, vmax: float = 3.0):
    """Render a gridded SST-anomaly field as a map (land shows as gaps)."""
    mesh = ax.pcolormesh(g.lons, g.lats, g.values, cmap="RdBu_r",
                         vmin=-vmax, vmax=vmax, shading="auto")
    # Nino-3.4 box (lon 190-240, lat -5..5)
    ax.add_patch(plt.Rectangle((190, -5), 50, 10, fill=False, edgecolor="#111",
                               lw=1.6, ls="--"))
    ax.text(215, 6.5, "Nino-3.4", ha="center", fontsize=8, fontweight="bold")
    ax.axhline(0, color="#555", lw=0.6, ls=":")
    ax.set_xlabel("longitude (degE)"); ax.set_ylabel("latitude")
    ax.set_title(title)
    ax.set_facecolor("#efe9df")   # land/background tone
    return mesh


def fig_sst_current() -> str:
    """Current tropical-Pacific SST anomaly field (satellite imaging)."""
    d = sat.latest_date()
    g = sat.to_grid(sat.fetch_sst_anom(d))
    fig, ax = plt.subplots(figsize=(10, 4.2))
    mesh = _sst_map(ax, g, f"Tropical-Pacific SST anomaly  ({d})  -  NOAA OISST v2.1")
    fig.colorbar(mesh, ax=ax, fraction=0.025, pad=0.02, label="SST anomaly (degC)")
    return _save(fig, "10_sst_current.png")


def fig_sst_composite() -> str:
    """Super-El-Nino SST-anomaly composite (Jan 1983/1998/2016)."""
    g = sat.super_composite()
    fig, ax = plt.subplots(figsize=(10, 4.2))
    mesh = _sst_map(ax, g, "Super El Nino SST-anomaly composite  "
                            "(Jan 1983 / 1998 / 2016)  -  the 'El Nino tongue'")
    fig.colorbar(mesh, ax=ax, fraction=0.025, pad=0.02, label="SST anomaly (degC)")
    return _save(fig, "11_sst_composite.png")


def fig_nino34_validation() -> str:
    """Satellite-derived Nino-3.4 vs official CPC ONI."""
    v = sat.validate_nino34()
    dates = [np.datetime64(d) for d in v.dates]
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.plot(dates, v.oni_cpc, color="#1a1a2e", lw=1.6, label="CPC ONI (official)")
    ax.plot(dates, v.nino34_grid, color=C_ACCENT, lw=1.4, ls="--",
            label="Nino-3.4 from satellite imagery")
    ax.axhline(0, color="#888", lw=0.8)
    ax.axhline(2.0, color=C_WARM, lw=0.8, ls=":")
    ax.text(dates[2], 2.05, "super threshold", fontsize=8, color=C_WARM)
    ax.set_ylabel("SST anomaly (degC)")
    ax.set_title(f"Reproducing the index from the pixels: "
                 f"r={v.correlation:.3f}, RMSE={v.rmse:.2f}C")
    ax.legend(fontsize=9)
    return _save(fig, "12_nino34_validation.png")


def fig_global_sst() -> str:
    """Near-global super-El-Nino SST-anomaly composite (planetary teleconnection)."""
    g = sat.super_composite(sat.GLOBAL, stride=8)
    fig, ax = plt.subplots(figsize=(11, 5))
    mesh = ax.pcolormesh(g.lons, g.lats, g.values, cmap="RdBu_r",
                         vmin=-2.5, vmax=2.5, shading="auto")
    ax.add_patch(plt.Rectangle((190, -5), 50, 10, fill=False, edgecolor="#111",
                               lw=1.4, ls="--"))
    ax.axhline(0, color="#555", lw=0.5, ls=":")
    ax.set_facecolor("#efe9df")
    ax.set_xlabel("longitude (degE)"); ax.set_ylabel("latitude")
    ax.set_title("Super El Nino: near-global SST-anomaly composite (Jan 1983/1998/2016)")
    fig.colorbar(mesh, ax=ax, fraction=0.025, pad=0.02, label="SST anomaly (degC)")
    return _save(fig, "13_global_sst.png")


def fig_global_teleconnections() -> str:
    """Region x hazard impact heatmap across continents, with confidence."""
    cat = gt.CATALOG
    rows = [f"{r.name}  [{gt.CONFIDENCE[r.confidence][:1].upper()}]" for r in cat]
    M = np.array([[r.impacts[h] for h in gt.HAZARDS] for r in cat], float)
    fig, ax = plt.subplots(figsize=(9, 8.5))
    im = ax.imshow(M, cmap="RdBu_r", vmin=-2, vmax=2, aspect="auto")
    ax.set_xticks(range(len(gt.HAZARDS)))
    ax.set_xticklabels([h.capitalize() for h in gt.HAZARDS])
    ax.set_yticks(range(len(rows))); ax.set_yticklabels(rows, fontsize=8.5)
    for i, r in enumerate(cat):
        for j, h in enumerate(gt.HAZARDS):
            v = r.impacts[h]
            if v != 0:
                ax.text(j, i, f"{'+' if v > 0 else ''}{v}", ha="center",
                        va="center", fontsize=8,
                        color="#fff" if abs(v) == 2 else "#111")
    # continent separators
    prev = None
    for i, r in enumerate(cat):
        if prev is not None and r.continent != prev:
            ax.axhline(i - 0.5, color="#222", lw=1.6)
        prev = r.continent
    cb = fig.colorbar(im, ax=ax, fraction=0.035, pad=0.03,
                      ticks=[-2, -1, 0, 1, 2])
    cb.set_label("hazard risk: suppressed (-) <-> elevated (+)")
    ax.set_title("El Nino (DJF) impact by continent  -  [letter] = confidence\n"
                 "(V=very high, H=high, M=medium, L=low)")
    return _save(fig, "14_global_teleconnections.png")


def fig_economy_gdp() -> str:
    """Estimated global income losses from past El Ninos + century projection."""
    labels = list(econ.GDP_LOSSES_TRILLIONS.keys())
    vals = list(econ.GDP_LOSSES_TRILLIONS.values())
    fig, ax = plt.subplots(figsize=(8.5, 4.4))
    bars = ax.bar([l.split(" event")[0] for l in labels], vals,
                  color=[C_WARM, "#7a0f1f"], edgecolor="#333", width=0.5)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.1, f"${v}tn",
                ha="center", fontweight="bold")
    ax.set_ylabel("global income lost in following ~5 yr (trillion USD)")
    ax.set_ylim(0, 7)
    ax.set_title("The economic bill of super El Nino\n(Callahan & Mankin 2023, Science)")
    ax.text(0.5, -0.30, f"21st-century cumulative projection under warming: "
            f"${econ.CENTURY_PROJECTION_TRILLIONS:.0f} trillion",
            transform=ax.transAxes, ha="center", fontsize=11,
            color=C_ACCENT, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.5", fc="#fff6ef", ec=C_ACCENT))
    return _save(fig, "15_economy_gdp.png")


def fig_economy_commodities() -> str:
    """Commodity price-direction risk under El Nino, by confidence."""
    cs = sorted(econ.COMMODITIES, key=lambda c: c.price_effect)
    names = [c.name for c in cs]
    vals = [c.price_effect for c in cs]
    colors = [C_COLD if v < 0 else (C_WARM if v >= 2 else "#e8865a") for v in vals]
    fig, ax = plt.subplots(figsize=(8.5, 5))
    ax.barh(names, vals, color=colors, edgecolor="#333")
    ax.axvline(0, color="#555", lw=0.9)
    for c in cs:
        x = c.price_effect
        ax.text(x + (0.06 if x >= 0 else -0.06), names.index(c.name),
                gt.CONFIDENCE[c.confidence][:1].upper(),
                va="center", ha="left" if x >= 0 else "right", fontsize=9,
                color="#444")
    ax.set_xlim(-2.4, 2.6)
    ax.set_xticks([-2, -1, 0, 1, 2])
    ax.set_xticklabels(["--", "-", "0", "+", "++"])
    ax.set_xlabel("expected price effect under El Nino  (letter = confidence)")
    ax.set_title("Commodity price pressure from El Nino\n"
                 "(drought in key exporters -> mostly upward)")
    return _save(fig, "16_economy_commodities.png")


def fig_conflict_balance() -> str:
    """Diverging bars: which super-El-Nino factors favour Russia vs Ukraine."""
    facs = list(reversed(conf.RU_UA_FACTORS))    # top = first listed
    names = [f.factor for f in facs]
    tilts = [f.tilt for f in facs]
    colors = ["#b2182b" if t > 0 else ("#2166ac" if t < 0 else "#999")
              for t in tilts]
    fig, ax = plt.subplots(figsize=(9.5, 5))
    ax.barh(names, tilts, color=colors, edgecolor="#333")
    ax.axvline(0, color="#222", lw=1)
    for i, f in enumerate(facs):
        if f.tilt != 0:
            ax.text(f.tilt + (0.07 if f.tilt > 0 else -0.07), i,
                    conf.CONF[f.confidence][:1].upper(), va="center",
                    ha="left" if f.tilt > 0 else "right", fontsize=9, color="#444")
    ax.set_xlim(-2.5, 2.5)
    ax.set_xticks([-2, -1, 0, 1, 2])
    ax.set_xticklabels(["+2", "+1", "0", "+1", "+2"])
    ax.text(0.02, -0.16, "<- favours UKRAINE", transform=ax.transAxes,
            color="#2166ac", fontweight="bold", fontsize=11)
    ax.text(0.98, -0.16, "favours RUSSIA ->", transform=ax.transAxes,
            ha="right", color="#b2182b", fontweight="bold", fontsize=11)
    b = conf.ru_ua_balance()
    ax.set_title(f"Russia-Ukraine war: super-El-Nino factor balance\n"
                 f"{b['verdict']} (weighted {b['confidence_weighted_score']:+.2f}; "
                 f"letter = confidence)", fontsize=12, pad=14)
    return _save(fig, "17_conflict_balance.png")


def fig_escalation_risk() -> str:
    """Per-theater baseline risk + super-El-Nino threat-multiplier increment."""
    ths = list(reversed(conf.THEATERS))
    names = [t.theater for t in ths]
    base = [t.baseline_risk for t in ths]
    delta = [t.el_nino_delta for t in ths]
    fig, ax = plt.subplots(figsize=(9.5, 4.8))
    ax.barh(names, base, color="#9aa6bd", edgecolor="#333", label="baseline risk (KB 0-5)")
    ax.barh(names, delta, left=base, color=C_ACCENT, edgecolor="#333",
            label="super-El-Nino increment")
    for i, t in enumerate(ths):
        ax.text(t.baseline_risk + t.el_nino_delta + 0.06, i,
                f"+{t.el_nino_delta:.1f} [{conf.CONF[t.confidence][:1].upper()}]",
                va="center", fontsize=8.5, color="#7a0f1f")
    ax.set_xlim(0, 5)
    ax.set_xlabel("theater risk (0-5 scale; increment = climate threat-multiplier)")
    ax.legend(fontsize=9, loc="lower right")
    e = conf.escalation_assessment()
    ax.set_title("WW3 escalation risk: super El Nino as a threat multiplier\n"
                 f"intrastate onset up to ~{e['hsiang']['onset_multiplier_el_nino_vs_la_nina']:.0f}x "
                 "in affected tropics (Hsiang 2011); great-power war remains decision-driven",
                 fontsize=11)
    return _save(fig, "18_escalation_risk.png")


def generate_all(analysis: dict, grid: dict) -> dict[str, str]:
    """Produce every figure; return {key: path}."""
    df = comp.joined_winters()
    return {
        "enso_history": fig_enso_history(df),
        "composites": fig_composites(analysis),
        "regression": fig_regression(df, analysis["regression_roni"]),
        "qbo": fig_qbo(analysis),
        "mc_distributions": fig_mc_distributions(),
        "tercile_bars": fig_tercile_bars(grid),
        "ssw_tail": fig_ssw_tail(),
        "hazard_heatmap": fig_hazard_heatmap(),
        "precursors": fig_precursors(),
        "sst_current": fig_sst_current(),
        "sst_composite": fig_sst_composite(),
        "nino34_validation": fig_nino34_validation(),
        "global_sst": fig_global_sst(),
        "global_teleconnections": fig_global_teleconnections(),
        "economy_gdp": fig_economy_gdp(),
        "economy_commodities": fig_economy_commodities(),
        "conflict_balance": fig_conflict_balance(),
        "escalation_risk": fig_escalation_risk(),
    }


if __name__ == "__main__":
    a = comp.full_analysis()
    g = mc.scenario_grid()
    paths = generate_all(a, g)
    for k, p in paths.items():
        print(f"{k:<18} -> {p}")
