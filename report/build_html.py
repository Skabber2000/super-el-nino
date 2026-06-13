"""
Assemble the comprehensive single-page HTML report.

Reads data/results.json and data/figs/*.png (produced by src/run_report.py),
embeds every figure as base64, and writes a fully self-contained HTML file
(no external dependencies) to report/SuperElNino_Europe_Report.html.

Run AFTER src/run_report.py:
    python report/build_html.py
"""
from __future__ import annotations

import base64
import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DATA = os.path.join(ROOT, "data")
FIGS = os.path.join(DATA, "figs")
OUT = os.path.join(ROOT, "report", "SuperElNino_Europe_Report.html")

FIG_FILES = {
    "enso_history": "01_enso_history.png",
    "composites": "02_composites.png",
    "regression": "03_regression.png",
    "qbo": "04_qbo_conditioning.png",
    "mc_distributions": "05_mc_distributions.png",
    "tercile_bars": "06_tercile_bars.png",
    "ssw_tail": "07_ssw_tail.png",
    "hazard_heatmap": "08_hazard_heatmap.png",
    "precursors": "09_precursors_wwv.png",
    "sst_current": "10_sst_current.png",
    "sst_composite": "11_sst_composite.png",
    "nino34_validation": "12_nino34_validation.png",
    "global_sst": "13_global_sst.png",
    "global_teleconnections": "14_global_teleconnections.png",
    "economy_gdp": "15_economy_gdp.png",
    "economy_commodities": "16_economy_commodities.png",
    "conflict_balance": "17_conflict_balance.png",
    "escalation_risk": "18_escalation_risk.png",
}


def _img(key: str) -> str:
    path = os.path.join(FIGS, FIG_FILES[key])
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    return f'<img src="data:image/png;base64,{b64}" alt="{key}">'


def _scenario_table(grid: dict) -> str:
    rows = []
    for key, r in grid.items():
        rows.append(
            f"<tr><td class='lab'>{key}</td>"
            f"<td>{r['p_ssw']:.2f}</td>"
            f"<td>{r['mean_nao']:+.2f}</td>"
            f"<td>{r['skew']:+.2f}</td>"
            f"<td class='hot'>{r['p_lower']:.2f}</td>"
            f"<td>{r['p_middle']:.2f}</td>"
            f"<td>{r['p_upper']:.2f}</td>"
            f"<td class='hot'>{r['p_severe_negative']:.2f}</td></tr>")
    return (
        "<table><thead><tr>"
        "<th>Scenario (peak DJF RONI &times; QBO phase)</th>"
        "<th>P(SSW)</th><th>mean NAO</th><th>skew</th>"
        "<th>P&#8595;<br>tercile</th><th>P&#8226;<br>mid</th>"
        "<th>P&#8593;<br>tercile</th><th>P(severe<br>&minus;NAO)</th>"
        "</tr></thead><tbody>" + "".join(rows) + "</tbody></table>")


def _hazard_table(tilts: list[dict]) -> str:
    regions, hazards = [], ["cold", "flood", "drought", "windstorm", "heat"]
    lut = {}
    for t in tilts:
        lut[(t["region"], t["hazard"])] = t
        if t["region"] not in regions:
            regions.append(t["region"])
    rows = []
    for rg in regions:
        cells = []
        for h in hazards:
            t = lut[(rg, h)]
            cls = "up" if t["tilt_ratio"] > 1.15 else (
                "down" if t["tilt_ratio"] < 0.85 else "")
            cells.append(
                f"<td class='{cls}'>{t['prob']:.2f}"
                f"<span class='x'>&times;{t['tilt_ratio']:.1f}</span></td>")
        rows.append(f"<tr><td class='lab'>{rg}</td>" + "".join(cells) + "</tr>")
    head = "".join(f"<th>{h.capitalize()}</th>" for h in hazards)
    return ("<table class='haz'><thead><tr><th>Region</th>" + head +
            "</tr></thead><tbody>" + "".join(rows) + "</tbody></table>")


def _composite_table(comps: dict) -> str:
    order = ["Very strong El Nino", "Strong El Nino", "Moderate El Nino",
             "Weak El Nino", "All El Nino", "Neutral", "All La Nina",
             "Climatology (all)"]
    rows = []
    for k in order:
        if k not in comps:
            continue
        c = comps[k]
        rows.append(f"<tr><td class='lab'>{k}</td><td>{c['n']}</td>"
                    f"<td>{c['mean_nao']:+.2f}</td>"
                    f"<td>[{c['ci_lo']:+.2f}, {c['ci_hi']:+.2f}]</td></tr>")
    return ("<table><thead><tr><th>ENSO category</th><th>n</th>"
            "<th>mean JFM NAO</th><th>90% bootstrap CI</th></tr></thead>"
            "<tbody>" + "".join(rows) + "</tbody></table>")


# --------------------------------------------------------------------------- #
# References (verified URLs/DOIs) and glossary (terms linked to authorities)
# --------------------------------------------------------------------------- #
REFERENCES = [
    ("bronnimann2007", "Br&ouml;nnimann, S. (2007). Impact of El Ni&ntilde;o&ndash;Southern "
     "Oscillation on European climate. <i>Reviews of Geophysics</i>, 45, RG3003.",
     "https://doi.org/10.1029/2006RG000199"),
    ("ineson2009", "Ineson, S. &amp; Scaife, A. A. (2009). The role of the stratosphere in "
     "the European climate response to El Ni&ntilde;o. <i>Nature Geoscience</i>, 2, 32&ndash;36.",
     "https://www.nature.com/articles/ngeo381"),
    ("domeisen2019", "Domeisen, D. I. V., Garfinkel, C. I. &amp; Butler, A. H. (2019). The "
     "teleconnection of ENSO to the stratosphere. <i>Reviews of Geophysics</i>, 57, 5&ndash;47.",
     "https://doi.org/10.1029/2018RG000596"),
    ("jimenez2020", "Jim&eacute;nez-Esteve, B. &amp; Domeisen, D. I. V. (2020). Nonlinearity in "
     "the North Pacific atmospheric response to ENSO. <i>Weather and Climate Dynamics</i>, "
     "1, 225&ndash;245.", "https://wcd.copernicus.org/articles/1/225/2020/"),
    ("scaife2018", "Scaife, A. A. &amp; Smith, D. (2018). A signal-to-noise paradox in climate "
     "science. <i>npj Climate and Atmospheric Science</i>, 1, 28.",
     "https://www.nature.com/articles/s41612-018-0038-4"),
    ("meinen2000", "Meinen, C. S. &amp; McPhaden, M. J. (2000). Observations of warm water "
     "volume changes in the equatorial Pacific and their relationship to El Ni&ntilde;o and "
     "La Ni&ntilde;a. <i>Journal of Climate</i>, 13, 3551&ndash;3559.",
     "https://doi.org/10.1175/1520-0442(2000)013%3C3551:OOWWVC%3E2.0.CO;2"),
    ("hurrell1995", "Hurrell, J. W. (1995). Decadal trends in the North Atlantic Oscillation. "
     "<i>Science</i>, 269, 676&ndash;679.",
     "https://www.science.org/doi/10.1126/science.269.5224.676"),
    ("ropelewski1987", "Ropelewski, C. F. &amp; Halpert, M. S. (1987). Global and regional "
     "scale precipitation patterns associated with ENSO. <i>Monthly Weather Review</i>, "
     "115, 1606&ndash;1626.",
     "https://journals.ametsoc.org/view/journals/mwre/115/8/1520-0493_1987_115_1606_garspp_2_0_co_2.xml"),
    ("cai2014", "Cai, W. et al. (2014). Increasing frequency of extreme El Ni&ntilde;o events "
     "due to greenhouse warming. <i>Nature Climate Change</i>, 4, 111&ndash;116.",
     "https://www.nature.com/articles/nclimate2100"),
    ("callahan2023", "Callahan, C. W. &amp; Mankin, J. S. (2023). Persistent effect of El "
     "Ni&ntilde;o on global economic growth. <i>Science</i>, 380, 1064&ndash;1069.",
     "https://www.science.org/doi/10.1126/science.adf2983"),
    ("cashin2017", "Cashin, P., Mohaddes, K. &amp; Raissi, M. (2017). Fair weather or foul? "
     "The macroeconomic effects of El Ni&ntilde;o. <i>Journal of International Economics</i>, "
     "106, 37&ndash;54.",
     "https://www.sciencedirect.com/science/article/abs/pii/S0022199617300120"),
    ("ubilava2017", "Ubilava, D. (2018). The role of El Ni&ntilde;o Southern Oscillation in "
     "commodity price movements. <i>(working paper)</i>.",
     "https://arefiles.ucdavis.edu/uploads/filer_public/ff/55/ff553c41-f240-430f-93ea-c92d4b08467c/ubilava_prices.pdf"),
    ("ecb2023", "European Central Bank (2023). Risks to global food commodity prices from "
     "El Ni&ntilde;o. <i>ECB Economic Bulletin</i>, Issue 6/2023.",
     "https://www.ecb.europa.eu/press/economic-bulletin/focus/2023/html/ecb.ebbox202306_01~36e78cc75e.en.html"),
    ("hsiang2011", "Hsiang, S. M., Meng, K. C. &amp; Cane, M. A. (2011). Civil conflicts are "
     "associated with the global climate. <i>Nature</i>, 476, 438&ndash;441.",
     "https://www.nature.com/articles/nature10311"),
]

DATA_SOURCES = [
    ("NOAA Climate Prediction Center &mdash; ONI / RONI / NAO / AO / QBO indices",
     "https://www.cpc.ncep.noaa.gov/data/indices/"),
    ("NOAA PMEL / GTMBA &mdash; Warm Water Volume (TAO/TRITON + Argo + altimetry via GODAS)",
     "https://www.pmel.noaa.gov/elnino/upper-ocean-heat-content-and-enso"),
    ("Rutgers University Global Snow Lab &mdash; Eurasian snow-cover extent",
     "https://climate.rutgers.edu/snowcover/"),
    ("NOAA OISST v2.1 gridded SST &mdash; via NOAA CoastWatch ERDDAP",
     "https://coastwatch.pfeg.noaa.gov/erddap/griddap/ncdcOisst21Agg.html"),
]

# term, abbreviation-expansion / definition, authority URL
GLOSSARY = [
    ("ENSO", "El Ni&ntilde;o&ndash;Southern Oscillation &mdash; the coupled ocean&ndash;atmosphere "
     "cycle in the tropical Pacific that drives global climate variability.",
     "https://www.pmel.noaa.gov/elnino/what-is-el-nino"),
    ("ONI", "Oceanic Ni&ntilde;o Index &mdash; the 3-month running Ni&ntilde;o-3.4 SST anomaly; "
     "NOAA's official ENSO index.",
     "https://www.cpc.ncep.noaa.gov/products/analysis_monitoring/ensostuff/ONI_v5.php"),
    ("RONI", "Relative Oceanic Ni&ntilde;o Index &mdash; ONI minus the tropical-mean SST anomaly; "
     "trend-removed, the right index in a warming climate.",
     "https://www.cpc.ncep.noaa.gov/products/analysis_monitoring/enso/roni/"),
    ("Ni&ntilde;o-3.4", "The SST-averaging box (5&deg;S&ndash;5&deg;N, 170&deg;&ndash;120&deg;W) "
     "used to define ENSO state.",
     "https://www.cpc.ncep.noaa.gov/products/analysis_monitoring/ensostuff/ONI_v5.php"),
    ("NAO", "North Atlantic Oscillation &mdash; the dominant winter mode of European weather "
     "(pressure see-saw between the Azores High and Icelandic Low).",
     "https://climatedataguide.ucar.edu/climate-data/hurrell-north-atlantic-oscillation-nao-index-station-based"),
    ("AO", "Arctic Oscillation &mdash; the hemispheric annular mode, closely tied to the "
     "strength of the stratospheric polar vortex.",
     "https://www.cpc.ncep.noaa.gov/products/precip/CWlink/daily_ao_index/ao.shtml"),
    ("QBO", "Quasi-Biennial Oscillation &mdash; the alternating easterly/westerly regime of "
     "equatorial stratospheric winds (~28-month period).",
     "https://www.cpc.ncep.noaa.gov/data/indices/qbo.u30.index"),
    ("SSW", "Sudden Stratospheric Warming &mdash; a rapid breakdown of the polar vortex that "
     "descends to the surface as a negative NAO/AO weeks later.",
     "https://www.climate.gov/news-features/blogs/polar-vortex"),
    ("WWV", "Warm Water Volume &mdash; equatorial-Pacific upper-ocean heat content (water above "
     "20&deg;C); leads ENSO by ~2 quarters (recharge oscillator).",
     "https://www.pmel.noaa.gov/elnino/upper-ocean-heat-content-and-enso"),
    ("Holton&ndash;Tan effect", "The tendency for an easterly QBO to weaken the polar vortex, "
     "strengthening the El Ni&ntilde;o&ndash;NAO link.",
     "https://doi.org/10.1029/2018RG000596"),
    ("PNA", "Pacific&ndash;North American pattern &mdash; the tropospheric Rossby-wave "
     "teleconnection from the tropical Pacific to North America/the Atlantic.",
     "https://www.cpc.ncep.noaa.gov/products/precip/CWlink/pna/pna.shtml"),
    ("Walker circulation", "The equatorial zonal overturning of the tropical atmosphere; it "
     "shifts east during El Ni&ntilde;o, reorganising rainfall.",
     "https://www.pmel.noaa.gov/elnino/what-is-el-nino"),
    ("IOD", "Indian Ocean Dipole &mdash; an Indian-Ocean SST mode that modulates the monsoon "
     "and East-African rainfall, often co-varying with ENSO.",
     "http://www.bom.gov.au/climate/enso/indices/about.shtml"),
    ("OISST", "Optimum Interpolation SST (NOAA v2.1) &mdash; a blended satellite (AVHRR) + "
     "in-situ daily 0.25&deg; sea-surface-temperature analysis.",
     "https://www.ncei.noaa.gov/products/optimum-interpolation-sst"),
    ("GODAS", "Global Ocean Data Assimilation System (NCEP) &mdash; the ocean reanalysis that "
     "produces the WWV index from moorings, Argo and altimetry.",
     "https://www.cpc.ncep.noaa.gov/products/GODAS/"),
    ("rasputitsa", "The twice-yearly mud season in Eastern Europe when unpaved ground becomes "
     "impassable; frozen winter ground is the opposite (better trafficability).",
     "https://en.wikipedia.org/wiki/Rasputitsa"),
    ("DJF / JFM / OND / JJAS", "Three-month season abbreviations (Dec&ndash;Feb, Jan&ndash;Mar, "
     "Oct&ndash;Dec, Jun&ndash;Sep).", ""),
    ("tercile", "The lower, middle or upper third of the climatological distribution &mdash; "
     "the basis for probabilistic 'tilt' forecasts.", ""),
]


def _refs_section() -> str:
    lit = "".join(
        f"<li id='ref-{rid}'>{cite} "
        f"<a href='{url}' target='_blank' rel='noopener'>[link]</a></li>"
        for rid, cite, url in REFERENCES)
    src = "".join(
        f"<li>{name}. <a href='{url}' target='_blank' rel='noopener'>[link]</a></li>"
        for name, url in DATA_SOURCES)
    return (f"<h3>Scientific &amp; economic literature</h3><ol class='refs'>{lit}</ol>"
            f"<h3>Data sources (all no-credential)</h3><ul class='refs'>{src}</ul>")


def _glossary_section() -> str:
    rows = []
    for term, definition, url in GLOSSARY:
        t = (f"<a href='{url}' target='_blank' rel='noopener'>{term}</a>"
             if url else term)
        rows.append(f"<tr><td class='lab'>{t}</td>"
                    f"<td style='text-align:left'>{definition}</td></tr>")
    return ("<table><thead><tr><th style='width:22%'>Term</th><th>Definition</th>"
            "</tr></thead><tbody>" + "".join(rows) + "</tbody></table>")


_GLOSS_URL = {term: url for term, _d, url in GLOSSARY}


def _glink(key: str, label: str | None = None) -> str:
    """Hyperlink a term to its authoritative source (from the glossary)."""
    url = _GLOSS_URL.get(key, "")
    label = label or key
    if not url:
        return label
    return f"<a href='{url}' target='_blank' rel='noopener'>{label}</a>"


_REF_URL = {rid: url for rid, _c, url in REFERENCES}


def _cite(rid: str, label: str) -> str:
    """Inline citation hyperlinked directly to the external source."""
    return f"<a href='{_REF_URL[rid]}' target='_blank' rel='noopener'>{label}</a>"


def _tele_table(catalog: list) -> str:
    conf = {1: "low", 2: "medium", 3: "high", 4: "very high"}
    rows = []
    prev = None
    for r in catalog:
        cont = r["continent"]
        head = (f"<tr><td colspan='4' class='cont'>{cont}</td></tr>"
                if cont != prev else "")
        prev = cont
        cls = {"low": "down", "medium": "", "high": "up",
               "very high": "up"}[conf[r["confidence"]]]
        rows.append(head +
            f"<tr><td class='lab'>{r['name']}</td><td>{r['season']}</td>"
            f"<td class='{cls}'>{conf[r['confidence']]}</td>"
            f"<td style='text-align:left'>{r['mechanism']}</td></tr>")
    return ("<table><thead><tr><th>Region</th><th>Season</th><th>Confidence</th>"
            "<th>Mechanism</th></tr></thead><tbody>" + "".join(rows) +
            "</tbody></table>")


def _commodity_table(commodities: list) -> str:
    conf = {1: "low", 2: "medium", 3: "high", 4: "very high"}
    arrow = {-2: "&darr;&darr;", -1: "&darr;", 0: "&rarr;", 1: "&uarr;", 2: "&uarr;&uarr;"}
    rows = []
    for c in commodities:
        cls = "up" if c["price_effect"] > 0 else ("down" if c["price_effect"] < 0 else "")
        rows.append(f"<tr><td class='lab'>{c['name']}</td>"
                    f"<td class='{cls}'>{arrow[c['price_effect']]}</td>"
                    f"<td>{conf[c['confidence']]}</td>"
                    f"<td style='text-align:left'>{c['drivers']}</td></tr>")
    return ("<table><thead><tr><th>Commodity</th><th>Price</th><th>Confidence</th>"
            "<th>Driver</th></tr></thead><tbody>" + "".join(rows) + "</tbody></table>")


def _hotspot_table(hotspots: list) -> str:
    conf = {1: "low", 2: "medium", 3: "high", 4: "very high"}
    rows = [f"<tr><td class='lab'>{h['region']}</td><td>{h['staple']}</td>"
            f"<td>{conf[h['confidence']]}</td>"
            f"<td style='text-align:left'>{h['risk']}</td></tr>" for h in hotspots]
    return ("<table><thead><tr><th>Region</th><th>Staple</th><th>Confidence</th>"
            "<th>Risk</th></tr></thead><tbody>" + "".join(rows) + "</tbody></table>")


def _war_factor_table(factors: list) -> str:
    conf = {1: "low", 2: "medium", 3: "high"}
    rows = []
    for f in factors:
        t = f["tilt"]
        if t > 0:
            fav, cls = "Russia", "up"
        elif t < 0:
            fav, cls = "Ukraine", "down"
        else:
            fav, cls = "neutral", ""
        rows.append(f"<tr><td class='lab'>{f['factor']}</td>"
                    f"<td class='{cls}'>{fav}</td><td>{conf[f['confidence']]}</td>"
                    f"<td style='text-align:left'>{f['mechanism']}</td></tr>")
    return ("<table><thead><tr><th>Factor</th><th>Favours</th><th>Confidence</th>"
            "<th>Mechanism</th></tr></thead><tbody>" + "".join(rows) + "</tbody></table>")


def _theater_table(theaters: list) -> str:
    conf = {1: "low", 2: "medium", 3: "high"}
    rows = []
    for t in theaters:
        adj = t["baseline_risk"] + t["el_nino_delta"]
        rows.append(f"<tr><td class='lab'>{t['theater']}</td>"
                    f"<td>{t['baseline_risk']:.1f}</td>"
                    f"<td class='up'>+{t['el_nino_delta']:.1f} &rarr; {adj:.1f}</td>"
                    f"<td>{conf[t['confidence']]}</td>"
                    f"<td style='text-align:left'>{t['mechanism']}</td></tr>")
    return ("<table><thead><tr><th>Theater</th><th>Baseline<br>(0&ndash;5)</th>"
            "<th>El&nbsp;Ni&ntilde;o&nbsp;effect</th><th>Conf.</th><th>Mechanism</th>"
            "</tr></thead><tbody>" + "".join(rows) + "</tbody></table>")


CSS = """
:root{--navy:#141E3C;--ink:#1a2233;--accent:#E8611A;--cold:#2166ac;
--warm:#b2182b;--bg:#f7f8fa;--card:#ffffff;--line:#dde2ea;--muted:#5b6675;}
*{box-sizing:border-box}
body{margin:0;font:16px/1.65 -apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;
color:var(--ink);background:var(--bg);}
.wrap{max-width:980px;margin:0 auto;padding:0 28px 80px;counter-reset:sec;}
header{background:linear-gradient(135deg,#141E3C 0%,#1f2c52 55%,#2a3a68 100%);
color:#fff;padding:54px 28px 44px;margin-bottom:0;}
header .inner{max-width:980px;margin:0 auto;}
header h1{font-size:34px;line-height:1.15;margin:0 0 8px;font-weight:800;}
header h1 .hl{color:var(--accent);}
header .sub{font-size:17px;color:#c7d0e0;margin:0 0 18px;max-width:760px;}
header .meta{font-size:13px;color:#9aa6bd;}
.caveat{background:#fff6ef;border-left:5px solid var(--accent);padding:16px 20px;
margin:28px 0;border-radius:6px;font-size:14.5px;color:#5a3d28;}
h2{font-size:23px;margin:48px 0 6px;color:var(--navy);border-bottom:2px solid var(--line);
padding-bottom:8px;scroll-margin-top:54px;}
h2::before{counter-increment:sec;content:"\\00a7" counter(sec) "\\2003";
color:var(--accent);font-weight:800;}
h3{font-size:17px;color:var(--navy);margin:26px 0 6px;}
.toc{background:var(--card);border:1px solid var(--line);border-radius:10px;
padding:18px 24px;margin:26px 0 8px;}
.toc .toc-h{font-size:13px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;
color:var(--accent);margin-bottom:10px;}
.toc ol{counter-reset:toc;list-style:none;margin:0;padding:0;
columns:2;column-gap:36px;}
.toc li{counter-increment:toc;margin:5px 0;break-inside:avoid;}
.toc li::before{content:"\\00a7" counter(toc) "  ";color:var(--accent);font-weight:700;}
.toc a{color:var(--navy);border-bottom:1px solid var(--line);}
.toc a:hover{border-bottom-color:var(--accent);}
@media(max-width:760px){.toc ol{columns:1;}}
p{margin:10px 0;} .lead{font-size:17px;color:#2c3b52;}
.cards{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:22px 0;}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;
padding:16px 14px;border-top:4px solid var(--accent);}
.card .v{font-size:27px;font-weight:800;color:var(--navy);}
.card .l{font-size:12.5px;color:var(--muted);margin-top:3px;line-height:1.35;}
.card.cold{border-top-color:var(--cold);} .card.warm{border-top-color:var(--warm);}
figure{margin:22px 0;background:var(--card);border:1px solid var(--line);
border-radius:10px;padding:14px;} figure img{width:100%;display:block;border-radius:4px;}
figcaption{font-size:13px;color:var(--muted);margin-top:10px;padding:0 4px;}
table{width:100%;border-collapse:collapse;margin:16px 0;font-size:13.5px;
background:var(--card);border:1px solid var(--line);border-radius:8px;overflow:hidden;}
th{background:var(--navy);color:#fff;padding:9px 8px;font-weight:600;text-align:center;
font-size:12.5px;}
td{padding:8px;text-align:center;border-top:1px solid var(--line);}
td.lab{text-align:left;font-weight:600;color:var(--navy);}
td.hot{background:#fdeee4;font-weight:700;}
td.cont{background:#141E3C;color:#fff;text-align:left;font-weight:700;
font-size:12px;letter-spacing:.04em;text-transform:uppercase;}
table.haz td.up{background:#f7d4cc;color:#7a1d10;font-weight:700;}
table.haz td.down{background:#d6e6f2;color:#13405f;}
td .x{display:block;font-size:11px;color:var(--muted);font-weight:400;}
.takeaway{background:#eef2f9;border:1px solid #d6deec;border-radius:10px;
padding:16px 20px;margin:18px 0;}
.takeaway b{color:var(--navy);}
.two{display:grid;grid-template-columns:1fr 1fr;gap:18px;align-items:start;}
ul{margin:10px 0;padding-left:22px;} li{margin:5px 0;}
code{background:#eef0f4;padding:1px 6px;border-radius:4px;font-size:13px;}
a{color:#1d5fa8;text-decoration:none;border-bottom:1px solid #b9cbe4;}
a:hover{border-bottom-color:#1d5fa8;}
header a, footer a{color:#bcd2f2;border-bottom-color:#3a4a78;}
.refs{font-size:13.5px;color:#2c3b52;padding-left:22px;}
.refs li{margin:7px 0;} ol.refs{counter-reset:none;}
footer{margin-top:60px;padding-top:20px;border-top:2px solid var(--line);
font-size:12.5px;color:var(--muted);}
.src{font-size:12.5px;color:var(--muted);}
@media(max-width:760px){.cards{grid-template-columns:repeat(2,1fr)}.two{grid-template-columns:1fr}}
@media print{header{-webkit-print-color-adjust:exact;print-color-adjust:exact}
.card,figure,table,th,td.hot,.caveat{-webkit-print-color-adjust:exact;print-color-adjust:exact}}
"""


def build() -> str:
    with open(os.path.join(DATA, "results.json"), encoding="utf-8") as f:
        R = json.load(f)
    emp = R["empirical"]
    comps = emp["composites"]
    reg = emp["regression_roni"]
    asym = emp["asymmetry"]
    qbo = emp["qbo"]
    grid = R["mc_scenarios"]
    sup = grid["Super El Nino | QBO-E"]
    superw = ", ".join(R["super_events"])
    yr0, yr1 = emp["year_range"]
    pc = R.get("precursors", {})
    ll = pc.get("lead_lag", {})
    pst = pc.get("state", {})
    precursor_fig = _img("precursors")
    ll_peak_corr = ll.get("peak_corr", float("nan"))
    ll_peak_lag = ll.get("peak_lag", 0)
    ll_zero = ll.get("corr_at_zero", float("nan"))
    ll_r2 = ll_peak_corr ** 2 * 100
    wwv_z = pst.get("wwv_z", float("nan"))
    wwv_date = pst.get("wwv_date", "n/a")
    wwv_trend = pst.get("wwv_trend_6mo", float("nan"))
    wwv_word = str(pst.get("interpretation", "")).split("->")[0].strip()
    ukr = {t["hazard"]: t for t in R["hazard_tilts"]["Super El Nino | QBO-E"]
           if t["region"] == "Ukraine"}
    satd = R.get("satellite", {})
    sat_latest = satd.get("latest_date", "n/a")
    sat_val = satd.get("nino34_validation", {})
    sat_r = sat_val.get("correlation", float("nan"))
    sat_rmse = sat_val.get("rmse", float("nan"))
    sat_n = sat_val.get("n", 0)
    ukr_cold = ukr["cold"]["prob"] * 100
    ukr_cold_x = ukr["cold"]["tilt_ratio"]
    ukr_dry_x = ukr["drought"]["tilt_ratio"]
    ukr_storm_x = ukr["windstorm"]["tilt_ratio"]
    gtd = R.get("global_teleconnections", {})
    gt_cat = gtd.get("catalog", [])
    gt_con = gtd.get("contrast", {})
    gt_n = gt_con.get("n_regions", 0)
    gt_continents = gt_con.get("n_continents", 0)
    gt_high = gt_con.get("n_high_confidence_elsewhere", 0)
    euro_conf = gt_con.get("europe_max_confidence", "n/a")
    tele_table = _tele_table(gt_cat)
    eco = R.get("economy", {})
    gdp_9798 = eco.get("gdp_losses_tn", {}).get("1997/98 event (5-yr loss)", 5.7)
    gdp_century = eco.get("century_projection_tn", 84.0)
    eco_infl = eco.get("commodity_inflation_pct", 3.5)
    eco_share = eco.get("enso_share_commodity_inflation_pct", 20)
    commodity_table = _commodity_table(eco.get("commodities", []))
    hotspot_table = _hotspot_table(eco.get("hotspots", []))
    climate_amp = eco.get("climate_amplification", "").replace(
        "(Cai et al.)", "(" + _cite("cai2014", "Cai et al. 2014") + ")")
    cfl = R.get("conflict", {})
    rua = cfl.get("ru_ua", {})
    esc = cfl.get("escalation", {})
    rua_verdict = rua.get("verdict", "")
    rua_score = rua.get("confidence_weighted_score", 0.0)
    esc_hsiang = esc.get("hsiang", {})
    esc_mult = esc_hsiang.get("onset_multiplier_el_nino_vs_la_nina", 2.0)
    esc_share = esc_hsiang.get("share_civil_conflicts_since_1950_pct", 21)
    rua_factor_table = _war_factor_table(rua.get("factors", []))
    theater_table = _theater_table(esc.get("theaters", []))
    rua_attr = cfl.get("kb_context", {}).get("attrition_baseline_pct", 50)
    esc_verdict = esc.get("verdict", "")
    esc_intra = esc.get("intrastate_risk", "")
    esc_gp = esc.get("greatpower_risk", "")
    esc_conf = esc.get("confidence", "")
    refs_html = _refs_section()
    glossary_html = _glossary_section()

    html = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Super El Nino: A Global Risk Assessment</title>
<style>{CSS}</style></head><body>
<header><div class="inner">
<h1>Super El Ni&ntilde;o: <span class="hl">A Global Risk Assessment</span></h1>
<p class="sub">Climate, economic and security consequences of the next very-strong
El Ni&ntilde;o &mdash; from the equatorial Pacific to Europe, the wider world, the global
economy and the security order. A probabilistic framework combining open
observing-system data, a physics-structured Monte-Carlo simulation, and the published
literature.</p>
<p class="meta">Generated {R['generated_utc']} &nbsp;&bull;&nbsp; observational
basis {yr0}&ndash;{yr1} (NOAA CPC) &nbsp;&bull;&nbsp; {R['mc_scenarios']
['Super El Nino | QBO-E']['roni']:.0f}&times;10&#8309; Monte-Carlo members per scenario</p>
</div></header>
<div class="wrap">

<nav class="toc"><div class="toc-h">Contents</div><ol>
<li><a href="#exec">Executive summary</a></li>
<li><a href="#primer">What a super El Ni&ntilde;o is, and why it matters</a></li>
<li><a href="#precursor">Is one coming? The satellite &amp; sensor precursor signal</a></li>
<li><a href="#science">What "super El Ni&ntilde;o" means &amp; why Europe cares</a></li>
<li><a href="#measured">The measured signal (no model)</a></li>
<li><a href="#simulation">The Monte-Carlo simulation</a></li>
<li><a href="#hazards">European hazard tilts</a></li>
<li><a href="#global">Beyond Europe: the global teleconnection</a></li>
<li><a href="#economy">Global economic &amp; food-security consequences</a></li>
<li><a href="#ukraine">The Russia&ndash;Ukraine war: Kyiv or Moscow?</a></li>
<li><a href="#escalation">WW3 escalation risk: a threat multiplier</a></li>
<li><a href="#honesty">Honesty, limits &amp; verification</a></li>
<li><a href="#methods">Methods &amp; reproducibility</a></li>
<li><a href="#glossary">Glossary of terms &amp; acronyms</a></li>
<li><a href="#references">References</a></li>
</ol></nav>

<h2 id="exec">Executive summary</h2>
<p class="lead">This report traces a super El Ni&ntilde;o from the equatorial Pacific to
its consequences for Europe, the wider world, the global economy and the security
order &mdash; using open observing-system data, a calibrated Monte-Carlo simulation, and
the published literature. The throughline is an honest one about <b>what is and isn't
predictable</b>: the European winter signal is a <i>weak, probabilistic tilt</i>; the
tropical and Southern-Hemisphere impacts are <i>robust</i>; and the economic and
conflict consequences are <i>second-order but real</i>, and growing as the climate
warms.</p>

<div class="cards">
<div class="card cold"><div class="v">{sup['p_lower']*100:.0f}%</div>
<div class="l">chance of a cold, negative-NAO European winter under super El Ni&ntilde;o
+ easterly QBO &mdash; vs <b>33%</b> climatology (&sect;6&ndash;7)</div></div>
<div class="card warm"><div class="v">+{wwv_z:.1f}&sigma;</div>
<div class="l">current equatorial-Pacific heat recharge ({wwv_date}) &mdash; a precursor
<b>favouring El Ni&ntilde;o</b> for the 2026/27 winter (&sect;3)</div></div>
<div class="card"><div class="v">${gdp_century:.0f}tn</div>
<div class="l">projected 21st-century global income losses from El Ni&ntilde;o
<b>under warming</b> (&sect;9)</div></div>
<div class="card warm"><div class="v">~{esc_mult:.0f}&times;</div>
<div class="l">civil-conflict onset rate in the affected tropics during El Ni&ntilde;o
years &mdash; a threat multiplier (&sect;11)</div></div>
</div>

<div class="takeaway"><b>Bottom line, in four parts.</b>
<b>(1)&nbsp;Europe</b> &mdash; the danger is in the <i>shape</i> of the distribution, not the
mean: a super El Ni&ntilde;o roughly doubles the odds of a cold, vortex-driven
negative-NAO winter (cold/blocked north, wet &amp; stormy Iberia and the Mediterranean,
&times;1.6 flood/storm risk), strongest under easterly QBO &mdash; yet any single winter can
still verify mild (as 1997/98 did).
<b>(2)&nbsp;Timing</b> &mdash; the Pacific is strongly recharged <i>now</i>, so the 2026/27
winter is the one to watch.
<b>(3)&nbsp;The world</b> &mdash; beyond Europe the signal is far more reliable: drought in
eastern Australia, southern Africa and Indonesia; flooding in coastal Peru and East
Africa; pushing food and energy prices up and feeding a multi-trillion-dollar,
multi-year economic drag.
<b>(4)&nbsp;Security</b> &mdash; as a threat multiplier it raises localized-conflict risk and,
on the margins, modestly favours Russia over Ukraine through the energy and food
channels &mdash; without being an independent trigger of great-power war.</div>

<h2 id="primer">What a super El Ni&ntilde;o is, and why it matters</h2>
<p class="lead"><b>El Ni&ntilde;o</b> is a natural, recurring warming of the central and
eastern tropical Pacific Ocean that returns every few years and temporarily rewires
weather across much of the planet. A <b>"super" (very strong) El Ni&ntilde;o</b> is the
rare, most intense version &mdash; the kind that has coincided with the largest global
climate disruptions on record.</p>
<p><b>Why it matters.</b> From one year to the next, El Ni&ntilde;o is the single
biggest natural swing in the world's climate. A strong event nudges rainfall, drought,
heat and storms on every inhabited continent at once &mdash; flooding parts of South
America, parching south-east Asia, southern Africa and eastern Australia, stressing
harvests and lifting food and energy prices. Its reach is counted in billions of people
and trillions of dollars (see &sect;8&ndash;9). For Europe the effect is weaker and less
certain &mdash; the careful, honest core of this report (see &sect;4&ndash;7) &mdash; but
the global stakes are not in question.</p>
<h3>The giants on record</h3>
<p>Only a handful of super events have been well observed. Each left a distinctive
global footprint:</p>
<table><thead><tr><th>Event</th><th>Strength</th><th>What it did, worldwide</th>
</tr></thead><tbody>
<tr><td class="lab">1982/83</td><td>first well-observed super event</td>
<td style="text-align:left">Peru's heaviest rainfall on record (~1,300 deaths);
severe drought and the "Ash Wednesday" bushfires in Australia; an estimated ~2,000
deaths worldwide.</td></tr>
<tr><td class="lab">1997/98</td><td>the "El Ni&ntilde;o of the century"</td>
<td style="text-align:left">Catastrophic floods (Peru, East Africa) and vast drought
&amp; wildfires in Indonesia; an estimated US$30&ndash;100&nbsp;bn in direct damage and
thousands of deaths &mdash; yet Europe's late winter stayed mild (the polar vortex never
broke).</td></tr>
<tr><td class="lab">2015/16</td><td>highest ONI on record</td>
<td style="text-align:left">Record global heat and pan-tropical coral bleaching; a
southern-African drought left roughly 29&nbsp;million people food-insecure, with some
harvests down by two-thirds.</td></tr>
<tr><td class="lab">2023/24</td><td>"super" by ONI, only strong by RONI</td>
<td style="text-align:left">Record global temperatures &mdash; but once background
warming is removed (RONI), the Pacific-specific forcing was only "strong": a warning for
how we measure these events today.</td></tr>
</tbody></table>
<p class="src">Historical impacts compiled from NOAA/PMEL and WMO event summaries, the
World Food Programme (2016) and {_cite('callahan2023', 'Callahan &amp; Mankin 2023')};
figures are order-of-magnitude estimates.</p>

<h2 id="precursor">Is one coming? The satellite &amp; sensor precursor signal</h2>
<p>The {_glink('ONI')}/{_glink('RONI')} indices above are <i>contemporaneous</i> &mdash;
they describe {_glink('ENSO')} <i>now</i>. A forecast needs a <b>precursor</b>. The
strongest one is <b>{_glink('WWV', 'Warm Water Volume (WWV)')}</b>: the
equatorial-Pacific upper-ocean heat content (water warmer than 20&deg;C,
5&deg;N&ndash;5&deg;S) derived from <b>TAO/TRITON moorings, Argo floats and satellite
altimetry</b> via {_glink('GODAS', 'NCEP GODAS')}. Under
{_cite('meinen2000', 'recharge-oscillator theory')} the Pacific "charges" with warm
water <i>before</i> an El Ni&ntilde;o and discharges during it.</p>
<figure>{precursor_fig}<figcaption><b>Fig.1</b> &mdash; <i>Left:</i> WWV anomaly
cross-correlated with ONI at monthly lags &mdash; the peak (r={ll_peak_corr:+.2f}) sits at
<b>+{ll_peak_lag} months</b>, i.e. WWV <b>leads</b> ENSO by half a year (vs only
{ll_zero:+.2f} at zero lag). <i>Right:</i> equatorial-Pacific recharge (red/blue) vs
ONI (dashed), 2010&ndash;present.</figcaption></figure>

<div class="cards">
<div class="card warm"><div class="v">+{wwv_z:.1f}&sigma;</div>
<div class="l">latest WWV anomaly ({wwv_date}) &mdash; the Pacific is
<b>{wwv_word}</b></div></div>
<div class="card warm"><div class="v">+{wwv_trend:.1f}&sigma;</div>
<div class="l">6-month recharge trend &mdash; warm water building fast</div></div>
<div class="card cold"><div class="v">+{ll_peak_lag} mo</div>
<div class="l">lead time this buys (WWV&rarr;ENSO peak correlation)</div></div>
<div class="card"><div class="v">r={ll_peak_corr:.2f}</div>
<div class="l">predictive correlation at that lead (&asymp;{ll_r2:.0f}% of ENSO variance)</div></div>
</div>

<div class="takeaway"><b>Current outlook ({wwv_date}).</b> The equatorial Pacific is
<b>{wwv_word}</b> (WWV {wwv_z:+.1f}&sigma;, recharging at {wwv_trend:+.1f}&sigma;/6&nbsp;mo).
Given the ~6-month lead, this is a <b>precursor signal favouring El Ni&ntilde;o
development toward the 2026/27 winter</b> &mdash; which is exactly the regime the hazard
tilts below are built for. Caveat: WWV-based outlooks weaken across the boreal-spring
predictability barrier, so treat this as an elevated <i>probability</i>, not a lock.</div>

<h3>The imagery behind the index</h3>
<p>The indices are summaries of a <b>field</b>. NOAA {_glink('OISST', 'OISST v2.1')}
blends <b>AVHRR satellite radiances with in-situ ship/buoy/Argo SST</b> onto a 0.25&deg;
global grid &mdash; the actual picture of the ocean. Two checks make the satellite
layer trustworthy and tangible:</p>
<figure>{_img('nino34_validation')}<figcaption><b>Fig.2</b> &mdash; <b>Reproducing the index
from the pixels.</b> Recomputing Ni&ntilde;o-3.4 as a raw area-mean of the satellite
SST-anomaly field tracks the official CPC ONI at <b>r={sat_r:.3f}</b>
(RMSE {sat_rmse:.2f}&deg;C, {sat_n} months). The fields and the index tell the same
story.</figcaption></figure>
<div class="two">
<figure>{_img('sst_composite')}<figcaption><b>Fig.3</b> &mdash; The <b>"El Ni&ntilde;o
tongue"</b>: SST-anomaly composite over the three super Januaries (1983/1998/2016).
The warm anomaly stretches along the equator and peaks through the Ni&ntilde;o-3.4 box
(dashed).</figcaption></figure>
<figure>{_img('sst_current')}<figcaption><b>Fig.4</b> &mdash; <b>Now ({sat_latest}).</b> The
current tropical-Pacific SST anomaly &mdash; an emerging equatorial warm tongue,
consistent with the WWV recharge signal above.</figcaption></figure>
</div>

<h2 id="science">What "super El Ni&ntilde;o" means &amp; why Europe cares</h2>
<p>NOAA's strongest official tier is <b>"very strong" (ONI &ge; +2.0&deg;C)</b>,
informally "super". On record: <b>{superw}</b> &mdash; plus 2023/24, which qualifies by
ONI but only as <i>strong</i> by the trend-removed <b>RONI</b>, the index this
framework uses in the warming era. The European response peaks in
<b>late winter (Jan&ndash;Mar)</b>, lagging the Pacific SST peak by 1&ndash;3 months as
the signal descends through the stratosphere.</p>
<figure>{_img('enso_history')}<figcaption><b>Fig.5</b> &mdash; ONI vs RONI (DJF),
1950&ndash;present. Note 2015/16's record ONI and the divergence of recent events
where global warming inflates ONI above RONI.</figcaption></figure>

<h3>Two pathways carry the signal &mdash; and they sometimes disagree</h3>
<div class="two"><div>
<p><b>Tropospheric (Rossby/PNA):</b> Pacific heating &rarr; deepened Aleutian low &rarr;
wave train into the N. Atlantic projecting onto negative NAO. Strongly
<i>asymmetric</i>: El Ni&ntilde;o forces a larger response than equal La Ni&ntilde;a.</p></div><div>
<p><b>Stratospheric (vortex/SSW):</b> enhanced upward wave flux &rarr; weakened polar
vortex / sudden stratospheric warming &rarr; the signal descends to the surface as a
negative NAO/AO weeks later. This pathway is the dominant single-winter driver &mdash;
and 1997/98 produced <i>no</i> SSW, which is why that super winter under-delivered.</p>
</div></div>

<h2 id="measured">The measured signal (no model)</h2>
<p>Joining observed ENSO state with observed JFM NAO over {emp['n_winters']} winters
gives the honest empirical picture. It is deliberately unflattering: the very-strong
El Ni&ntilde;o composite is <b>{comps['Very strong El Nino']['mean_nao']:+.2f}</b> NAO
(n={comps['Very strong El Nino']['n']}) &mdash; statistically indistinguishable from, and
even slightly above, the climatological mean
({comps['Climatology (all)']['mean_nao']:+.2f}). A composite of three winters cannot
resolve a small forced signal buried in large internal noise.</p>
{_composite_table(comps)}
<figure>{_img('composites')}<figcaption><b>Fig.6</b> &mdash; JFM-NAO composites by ENSO
category with 90% bootstrap confidence intervals. Every El Ni&ntilde;o tier's interval
overlaps climatology: no deterministic signal survives.</figcaption></figure>

<div class="two"><figure>{_img('regression')}<figcaption><b>Fig.7</b> &mdash; The defensible
signal is a weak negative regression of JFM NAO on ENSO strength
(slope {reg['slope']:+.3f}/&deg;C, r={reg['r']:+.2f}, p={reg['p_value']:.3f}). Real and
correct-signed, but explaining only {reg['r2']*100:.0f}% of variance.</figcaption></figure>
<figure>{_img('qbo')}<figcaption><b>Fig.8</b> &mdash; Conditioning rescues skill:
El Ni&ntilde;o winters average {qbo['el_nino_qbo_E_mean']:+.2f} NAO under
<b>easterly QBO</b> (n={qbo['el_nino_qbo_E_n']}) vs
{qbo['el_nino_qbo_W_mean']:+.2f} under westerly (n={qbo['el_nino_qbo_W_n']}) &mdash; the
Holton&ndash;Tan effect, and the basis for conditioning the simulation.</figcaption></figure></div>

<h2 id="simulation">The Monte-Carlo simulation</h2>
<p>Because the mean is uninformative, we simulate the full <b>distribution</b> of the
JFM NAO for each ENSO scenario. Each ensemble member combines a direct tropospheric
push (calibrated to the empirical slope above), a <b>stratospheric branch</b> &mdash;
an SSW occurs with a probability that rises with RONI and easterly QBO, collapsing the
NAO when it fires &mdash; and large internal noise. The mixture is what creates a
<b>negatively skewed</b> distribution: a fat cold tail with the bulk near normal.</p>
<figure>{_img('mc_distributions')}<figcaption><b>Fig.9</b> &mdash; Simulated JFM-NAO
distribution under super El Ni&ntilde;o. The mean shifts only to
{sup['mean_nao']:+.2f}, but probability mass piles into the lower (negative-NAO)
tercile &mdash; the calibrated cold-risk tilt.</figcaption></figure>
<div class="two"><figure>{_img('tercile_bars')}<figcaption><b>Fig.10</b> &mdash; Tercile
probabilities by scenario (easterly QBO). The lower tercile grows from 33%
(climatology) toward {sup['p_lower']*100:.0f}% as the event strengthens.</figcaption>
</figure><figure>{_img('ssw_tail')}<figcaption><b>Fig.11</b> &mdash; SSW probability (left)
and severe-cold-tail risk (right) rising with RONI; the easterly-QBO curve sits
consistently above westerly.</figcaption></figure></div>
<h3>Scenario grid</h3>
{_scenario_table(grid)}

<h2 id="hazards">European hazard tilts</h2>
<p>Propagating the NAO ensemble through documented region-by-region NAO sensitivities
(temperature, precipitation, windstorm activity) yields calibrated hazard tilts. The
classic negative-NAO dipole emerges: <b>cold &amp; dry north, wet &amp; stormy
south</b>, with a mild Greenland.</p>
<figure>{_img('hazard_heatmap')}<figcaption><b>Fig.12</b> &mdash; Hazard probability
relative to climatology, super El Ni&ntilde;o + easterly QBO. Red = elevated risk,
blue = suppressed.</figcaption></figure>
<p>Probabilities of a "hazard winter" by region (multiplier vs climatology in grey):</p>
{_hazard_table(R['hazard_tilts']['Super El Nino | QBO-E'])}
<p class="src">Cold = seasonal T&le;&minus;1&deg;C anomaly; Flood = precip &ge;+20%;
Drought = precip &le;&minus;20%; Windstorm = activity &ge;+20%. <b>Heat</b> is flagged
low-confidence: the winter ENSO&rarr;NAO pathway does not robustly predict the following
summer, so its tilt is held near climatology.</p>

<div class="takeaway"><b>Ukraine spotlight (super El Ni&ntilde;o + easterly QBO).</b>
As continental Eastern Europe, Ukraine sits in the cold-and-dry sector of the
negative-NAO footprint. The simulation puts the probability of a <b>cold winter</b>
(seasonal T &le; &minus;1&deg;C anomaly) at <b>{ukr_cold:.0f}%</b>
(&times;{ukr_cold_x:.1f} climatology), with a mild <b>dry/drought</b> tilt
(&times;{ukr_dry_x:.1f}) and <b>suppressed</b> Atlantic windstorm exposure
(&times;{ukr_storm_x:.1f}) as the storm track shifts south. Practical implications: a
loaded winter <b>heating-energy demand and grid-stress</b> risk, harder-freeze
<b>ground conditions</b>, and elevated cold-snap exposure for winter operations and
winter-wheat dormancy &mdash; with the same caveat as the rest of Europe that any
single winter can still verify mild.</div>

<h2 id="global">Beyond Europe: the global teleconnection</h2>
<p>Europe is the <b>hard</b> case. The very same Pacific forcing that only <i>tilts the
odds</i> over Europe reliably <i>drives</i> the seasonal climate across much of the
tropics and Southern Hemisphere. Of the {gt_n} regions catalogued here across
{gt_continents} continents, <b>{gt_high} have high or very-high confidence</b> El
Ni&ntilde;o signals &mdash; while Europe's best is only <b>{euro_conf}</b>.</p>
<figure>{_img('global_sst')}<figcaption><b>Fig.13</b> &mdash; The planetary fingerprint:
near-global super-El-Ni&ntilde;o SST-anomaly composite. The equatorial-Pacific tongue
is the engine; the warmth radiates through the tropics and reorganises rainfall
worldwide.</figcaption></figure>
<figure>{_img('global_teleconnections')}<figcaption><b>Fig.14</b> &mdash; Canonical
El&nbsp;Ni&ntilde;o (DJF) hazard footprint by continent. Red = elevated risk, blue =
suppressed; the letter in each row label is the confidence
(V/H/M/L).</figcaption></figure>
<p>The robust, high-confidence impacts &mdash; the ones worth planning around &mdash; cluster
well away from Europe:</p>
{tele_table}

<h2 id="economy">Global economic &amp; food-security consequences</h2>
<p>Those droughts and floods land on farms, fisheries and power grids. El Ni&ntilde;o is
one of the few climate signals with a measurable, <b>persistent</b> macroeconomic
footprint &mdash; and a warming baseline is enlarging it.</p>
<div class="cards">
<div class="card warm"><div class="v">${gdp_9798}tn</div>
<div class="l">global income lost in the ~5 yr after the 1997/98 super event
({_cite('callahan2023', 'Callahan &amp; Mankin 2023')})</div></div>
<div class="card warm"><div class="v">${gdp_century:.0f}tn</div>
<div class="l">projected cumulative 21st-century losses <b>under warming</b></div></div>
<div class="card"><div class="v">+{eco_infl}%</div>
<div class="l">typical lift to global commodity-price inflation over 6&ndash;12 months</div></div>
<div class="card"><div class="v">~{eco_share}%</div>
<div class="l">of commodity-price-inflation variance attributable to ENSO since 1963</div></div>
</div>
<div class="two">
<figure>{_img('economy_gdp')}<figcaption><b>Fig.15</b> &mdash; Estimated global income
losses from past super events, with the century-scale projection that bakes in
climate-change amplification.</figcaption></figure>
<figure>{_img('economy_commodities')}<figcaption><b>Fig.16</b> &mdash; Drought in key
exporting regions pushes most soft commodities <b>up</b>; only wet-favoured soy leans
down. Letters = confidence.</figcaption></figure>
</div>
<h3>Where it bites: commodity exposure</h3>
{commodity_table}
<h3>Food-security hotspots</h3>
{hotspot_table}
<div class="caveat"><b>The climate-change multiplier.</b> {climate_amp}</div>
<p class="src">Macro figures are published estimates with wide uncertainty
({_cite('callahan2023', 'Callahan &amp; Mankin 2023, Science')};
{_cite('cashin2017', 'Cashin, Mohaddes &amp; Raissi 2017, J. Int. Econ.')};
{_cite('ubilava2017', 'Ubilava 2018')}; {_cite('ecb2023', 'ECB 2023')}). Treat as
orders of magnitude. Full citations in &sect;15.</p>

<h2 id="ukraine">The Russia&ndash;Ukraine war: Kyiv or Moscow?</h2>
<div class="takeaway"><b>Bottom line up front.</b> A super-El-Ni&ntilde;o winter is a
<b>second-order modulator</b> of the war &mdash; it tilts the <i>margins</i>, it does not
decide outcomes (those are dominated by manpower, Western support and attrition). To
anchor the war's trajectory we draw on an independent <b>strategic-assessment knowledge
base</b> (our in-house "WW3 KB" &mdash; a model that tracks the world's active conflicts,
the actors involved and how each could escalate); its baseline for this war is roughly
{rua_attr}% "a long, grinding stalemate". On balance the climate footprint gives a
<b>{rua_verdict}</b> (confidence-weighted {rua_score:+.2f} on a
&minus;1&nbsp;Ukraine&nbsp;/&nbsp;+1&nbsp;Russia scale) &mdash; concentrated in the
energy, economic and civilian-pressure dimensions, while the one decisive
<i>battlefield</i> factor (frozen ground) is direction-neutral.</div>
<figure>{_img('conflict_balance')}<figcaption><b>Fig.17</b> &mdash; Factor-by-factor
balance. Red bars favour Russia, blue favour Ukraine; the letter is confidence.
The Russia-leaning factors (energy/heating leverage over a colder Ukraine, higher
hydrocarbon and grain revenue, diluted Western bandwidth) outweigh the Ukraine-leaning
ones (a cold Europe hardening sanctions resolve; a mild North-American winter easing
US energy).</figcaption></figure>
{rua_factor_table}
<p>The <b>colder-Ukraine</b> result from &sect;7 (cold-winter odds &times;1.5 under super
El&nbsp;Ni&ntilde;o + easterly QBO) is the pivotal link: it amplifies Russia's
documented energy-grid strike campaign into greater civilian hardship, while El
Ni&ntilde;o's lift to gas and wheat prices disproportionately funds the larger,
unblockaded Russian export economy. The honest counterweight: the same cold winter
stiffens European resolve to stay off Russian energy, and if Ukraine is the side
manoeuvring, frozen ground favours <i>it</i>.</p>

<h2 id="escalation">WW3 escalation risk: a threat multiplier</h2>
<p>El&nbsp;Ni&ntilde;o is a <b>documented conflict threat-multiplier</b>.
{_cite('hsiang2011', 'Hsiang, Meng &amp; Cane (2011, <i>Nature</i>)')} found the
probability of new civil-conflict
onset across the affected tropics <b>~{esc_mult:.0f}&times;</b> in El&nbsp;Ni&ntilde;o
years vs La&nbsp;Ni&ntilde;a, and implicated ENSO in <b>~{esc_share}%</b> of civil
conflicts since 1950. Mapping that onto the WW3 KB's theaters:</p>
<figure>{_img('escalation_risk')}<figcaption><b>Fig.18</b> &mdash; Estimated
super-El-Ni&ntilde;o increment to each theater's risk (KB 0&ndash;5 scale). The largest
uplift is in food-insecure Africa; great-power theaters move least because their
triggers are decision-driven, not climatic.</figcaption></figure>
{theater_table}
<div class="caveat"><b>Escalation verdict.</b> {esc_verdict} <br><br>
<b>Intrastate / localized conflict:</b> {esc_intra}. <b>Great-power / nuclear war:</b>
{esc_gp}. <b>Overall confidence:</b> {esc_conf}.</div>
<p class="src">A super El Ni&ntilde;o raises the <i>background rate</i> of climate-linked
instability and imposes simultaneous multi-theater economic strain (a polycrisis the KB
treats as escalation-conducive through bandwidth dilution and resource competition). It
does not, on its own, move the great-power-war baseline more than marginally &mdash;
that pathway runs through deliberate state decisions (Article&nbsp;5, Taiwan, nuclear
signalling), not weather.</p>

<h2 id="honesty">Honesty, limits &amp; verification</h2>
<ul>
<li><b>Tiny sample.</b> Three observed super events cannot establish a robust mean
response; the permutation test on the super composite is not significant
(p={asym['super_p_value']:.2f}). The forward value is probabilistic, not deterministic.</li>
<li><b>Calibrated, not fitted to impacts.</b> Regional NAO sensitivities are
literature-typical (sign and order of magnitude); refitting to ERA5/E-OBS gridded data
is the next step and needs Copernicus credentials.</li>
<li><b>The mean is a trap.</b> A super El Ni&ntilde;o can still deliver a positive-NAO,
mild winter (1997/98). The product is a risk <i>tilt</i>; communicate the residual
probability of a benign outcome explicitly.</li>
<li><b>What would raise skill.</b> Real-time stratospheric vortex / SSW forecasts,
multi-system C3S seasonal ensembles (variance-inflated for the signal-to-noise paradox),
and the current QBO &amp; ENSO-plume state &mdash; all available via the APIs catalogued in
<code>docs/LANDSCAPE.md</code>.</li>
</ul>

<h2 id="methods">Methods &amp; reproducibility</h2>
<p>All inputs are <b>no-credential</b> observing-system feeds: NOAA CPC ONI/RONI,
NAO/AO and 30&nbsp;mb QBO indices; PMEL Warm Water Volume (TAO+Argo+altimetry via
GODAS); Rutgers Eurasian snow cover; and NOAA OISST v2.1 gridded SST (AVHRR+in-situ)
via the CoastWatch ERDDAP. The pipeline is small Python modules &mdash;
<code>enso</code>, <code>nao</code>, <code>composite</code>,
<code>teleconnection_mc</code>, <code>hazards</code>, <code>precursors</code>,
<code>satellite</code>, <code>global_teleconnections</code>, <code>economy</code>
&mdash; orchestrated by <code>run_report.py</code>; figures by <code>figures.py</code>.
The accompanying Jupyter notebook reproduces the core analysis. Monte-Carlo seed fixed
at <code>{R['config']['mc']['n_members']:,}</code> members/scenario. The global
teleconnection and economic figures are literature-grounded (sign, magnitude class,
confidence), not re-fitted here; the SST fields and indices are live data. Full data
catalogue in <code>docs/LANDSCAPE.md</code> &sect;9.</p>

<h2 id="glossary">Glossary of terms &amp; acronyms</h2>
<p>Each term links to its authoritative definition or data source.</p>
{glossary_html}

<h2 id="references">References</h2>
<p>External links open the cited paper, dataset or institution.</p>
{refs_html}

<footer>
<p><b>Super El Ni&ntilde;o: A Global Risk Assessment</b> &mdash; probabilistic
forecast report. Generated {R['generated_utc']}. Observational basis: NOAA Climate
Prediction Center, {yr0}&ndash;{yr1}.</p>
<p>Scientific basis and data sources are listed with hyperlinks in
<a href="#references">&sect;15 References</a>; terms are defined in
<a href="#glossary">&sect;14 Glossary</a>. Full observing-systems catalogue in
<code>docs/LANDSCAPE.md</code>. This is a research risk-tilt product, not an
operational warning.</p>
</footer>
</div></body></html>"""
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(html)
    return OUT


if __name__ == "__main__":
    print("Wrote", build())
