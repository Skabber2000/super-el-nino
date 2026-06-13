"""
Plot the ONI / RONI history and highlight super El Nino winters.

Light theme (white background). Runs with no credentials — uses src.enso.
    python src/plot_enso.py
Writes data/enso_history.png
"""
from __future__ import annotations

import os

import matplotlib

matplotlib.use("Agg")  # headless-safe
import matplotlib.pyplot as plt
import pandas as pd

from enso import fetch_oni, fetch_roni, build_winters, SUPER_THRESHOLD

# --- light theme ---
plt.rcParams.update({
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "savefig.facecolor": "white",
    "axes.edgecolor": "#444",
    "axes.grid": True,
    "grid.color": "#e6e6e6",
    "font.size": 10,
})

OUT = os.path.join(os.path.dirname(__file__), "..", "data", "enso_history.png")


def _season_to_decimal(seas: str, yr: int) -> float:
    """Map a 3-month season label + year to a decimal year for the x-axis."""
    centres = {
        "DJF": 1, "JFM": 2, "FMA": 3, "MAM": 4, "AMJ": 5, "MJJ": 6,
        "JJA": 7, "JAS": 8, "ASO": 9, "SON": 10, "OND": 11, "NDJ": 12,
    }
    return yr + (centres.get(seas, 6) - 0.5) / 12.0


def main() -> None:
    oni = fetch_oni()
    roni = fetch_roni()
    oni["t"] = [_season_to_decimal(s, y) for s, y in zip(oni["SEAS"], oni["YR"])]

    fig, ax = plt.subplots(figsize=(13, 5.5))

    ax.fill_between(oni["t"], 0, oni["ONI"], where=oni["ONI"] >= 0,
                    color="#d9534f", alpha=0.30, interpolate=True)
    ax.fill_between(oni["t"], 0, oni["ONI"], where=oni["ONI"] < 0,
                    color="#4a90d9", alpha=0.30, interpolate=True)
    ax.plot(oni["t"], oni["ONI"], color="#b52b27", lw=1.1, label="ONI")

    if roni is not None:
        roni["t"] = [_season_to_decimal(s, y) for s, y in zip(roni["SEAS"], roni["YR"])]
        ax.plot(roni["t"], roni["RONI"], color="#2e7d32", lw=1.0, ls="--",
                label="RONI (trend-removed)")

    for thr, c in [(0.5, "#bbb"), (2.0, "#d9534f")]:
        ax.axhline(thr, color=c, lw=0.8, ls=":")
        ax.axhline(-thr, color=c, lw=0.8, ls=":")
    ax.axhline(0, color="#333", lw=0.8)

    # annotate super events
    for w in build_winters():
        if w.is_super:
            t = _season_to_decimal("DJF", w.djf_year)
            ax.annotate(w.winter, xy=(t, w.oni_djf), xytext=(t, w.oni_djf + 0.45),
                        ha="center", fontsize=8, color="#7a1f1c",
                        arrowprops=dict(arrowstyle="-", color="#7a1f1c", lw=0.7))

    ax.set_title("ENSO history — ONI vs RONI, with super (very strong) El Nino winters "
                 f"(>= +{SUPER_THRESHOLD:.1f} C)", fontsize=12)
    ax.set_xlabel("year")
    ax.set_ylabel("SST anomaly (C), Nino 3.4")
    ax.set_xlim(oni["t"].min(), oni["t"].max())
    ax.legend(loc="upper left", framealpha=0.9)
    fig.tight_layout()
    fig.savefig(OUT, dpi=130)
    print(f"wrote {os.path.abspath(OUT)}")


if __name__ == "__main__":
    main()
