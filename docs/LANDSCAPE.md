# Super El Niño → European Devastations: Methods, Tooling & API Landscape

*Survey compiled 2026-06-13. Coverage emphasis 2023–2026.*
*Scope: all hazard classes (winter cold/storms, floods & heavy rain, heat & drought). Companion runnable starter in `src/`.*

---

## 0. Executive summary

**The central scientific reality** governs everything below: the El Niño → Europe
signal is a **late-winter (Jan–Mar), negative-NAO-leaning *probability shift*** — not
a deterministic predictor. It is delivered by two partly competing pathways (a
tropospheric Rossby-wave/PNA route and a stratospheric polar-vortex/SSW route),
is **strongly asymmetric** (El Niño forces a larger North-Atlantic response than
La Niña), and is **probabilistic** (the 1997/98 super event produced *no* major
sudden stratospheric warming). Raw ENSO–Europe correlation is low (|r| ≲ 0.3–0.4),
the super-event sample is tiny (n≈3), the teleconnection is multidecadally
nonstationary, and seasonal models suffer the **signal-to-noise paradox**. **Plan
every forecast as a calibrated probability distribution conditioned on the vortex
/ QBO state, not a point forecast.**

**Practical consequence for tooling:** there is no single "super El Niño → European
disaster" model to download. The build is a **pipeline**: (1) ingest ENSO state,
(2) draw the seasonal/teleconnection signal from operational dynamical multi-model
ensembles (C3S) and/or AI models, (3) downscale to European extremes, (4) feed
hazard-specific operational systems (floods/drought/heat/storm), (5) verify
honestly. The good news: **every layer has a free, programmatically accessible API
and a mature open-source library.**

**Three things to get right immediately:**
1. **Use RONI, not raw ONI**, to rank event strength in the warming era. 2023/24 is
   a "super" event by ONI (peak ≈ +2.0) but only **strong** by RONI (≈ +1.2–1.5) —
   most of its ONI was global background warming, not Pacific-specific forcing. The
   teleconnection scales with the *relative* anomaly. *(Confirmed by the runnable
   starter: 2015/16 ONI +2.63 / RONI +2.22; 2023/24 ONI +1.92 / RONI +1.20.)*
2. **Condition on the stratosphere/QBO**, not on the ENSO index alone — single-index
   regression has near-useless skill for an individual winter.
3. **Apply variance inflation** to dynamical-model NAO forecasts (the signal-to-noise fix).

---

## 1. What "Super El Niño" means & why Europe should care

- **No official "super" tier.** NOAA's strongest official category is **"very strong"
  El Niño: ONI ≥ +2.0 °C** (ONI = 3-month running Niño-3.4 SST anomaly, ERSSTv5,
  sliding 30-yr base). Tiers: weak 0.5–0.9, moderate 1.0–1.4, strong 1.5–1.9, very
  strong ≥ 2.0.
- **Historical very-strong events:** 1982/83, 1997/98, 2015/16 — and 2023/24 *by ONI
  only*.
- **RONI (Relative ONI)** = Niño-3.4 anomaly minus tropical-mean (20°N–20°S) SST
  anomaly. Removes the secular warming trend so events are comparable across decades.
  **This is the single most important index choice in the warming era.**

| Event | ONI peak | RONI peak | Note |
|---|---|---|---|
| 1982/83 | ~+2.1 | ~+2.5 | first well-observed super event |
| 1997/98 | ~+2.4 | ~+2.4 | classic Eastern-Pacific super event; **no SSW** |
| 2015/16 | ~+2.6 | ~+2.2 | highest raw ONI on record; very stormy UK early winter (11 named storms) |
| 2023/24 | ~+2.0 | **~+1.5** | "super" by ONI, only **strong** by RONI; 9 UK named storms |

**Documented European impacts in strong/super winters** (Brönnimann 2007 review):
southward-shifted Atlantic cyclone track, wetter Mediterranean/Iberia, negative-NAO-
leaning cold late-winter spells in NE Europe — but **realized in some events, not
all**; inter-event variability is the most robust finding. The response **peaks
JFM**, lagging the Pacific SST peak (Nov–Dec) by 1–3 months (stratospheric descent
timescale).

Key sources: [NOAA CPC ONI v5](https://www.cpc.ncep.noaa.gov/products/analysis_monitoring/ensostuff/ONI_v5.php) ·
[NOAA CPC RONI](https://www.cpc.ncep.noaa.gov/products/analysis_monitoring/enso/roni/) ·
[Brönnimann 2007, *Rev. Geophys.*](https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2006RG000199) ·
[Ineson et al. 2026, *Atmos. Sci. Lett.* — Prediction of European Winter 2023/24](https://rmets.onlinelibrary.wiley.com/doi/10.1002/asl.70006)

---

## 2. The physics: how the signal reaches Europe (and why it's hard)

**Two pathways, both peaking in late winter:**

1. **Tropospheric (Rossby wave / PNA):** tropical-Pacific heating → stationary
   Rossby wave train → deepened Aleutian low → downstream wave-activity flux into
   the North Atlantic projecting onto **negative NAO**. **Strongly nonlinear /
   asymmetric** — strong El Niño gives a much larger response than equal-amplitude
   La Niña (La Niña saturates; El Niño doesn't). Detecting the nonlinearity needs
   40–70+ events vs the ~25 on record → fundamental sampling limit.
   *(Jiménez-Esteve & Domeisen 2020, WCD.)*
2. **Stratospheric (polar vortex / SSW):** deepened Aleutian low → enhanced upward
   planetary-wave flux → **weakened stratospheric polar vortex / raised SSW
   probability** → signal descends over weeks → surface **negative NAO/AO**: cold
   N. Europe & Eurasia, milder Greenland, southward storm track. The stratosphere is
   an *essential mediator* of the late-winter European response.
   *(Ineson & Scaife 2009, Nat. Geosci.; Domeisen, Garfinkel & Butler 2019, Rev. Geophys.)*

**Modulators / confounders:** SSW occurrence (the dominant single-winter driver),
**QBO phase** (Holton–Tan; interacts nonlinearly with ENSO), MJO, AMO/North-Atlantic
SST (sets multidecadal teleconnection strength), Eurasian snow, sea ice, solar cycle.

**Why deterministic prediction fails:** small forced signal + large internal NAO/
vortex noise + nonlinear/asymmetric response + nonstationary teleconnection + the
**signal-to-noise paradox** (models predict the *observed* NAO better than their
*own* members; predictable signal is too weak → ensembles must be variance-inflated;
RPC > 1). *(Scaife & Smith 2018, npj CAS; Scaife et al. 2014, GRL.)*

Sources: [Domeisen+ 2019](https://agupubs.onlinelibrary.wiley.com/doi/full/10.1029/2018RG000596) ·
[Ineson & Scaife 2009](https://www.nature.com/articles/ngeo381) ·
[Jiménez-Esteve & Domeisen 2020](https://wcd.copernicus.org/articles/1/225/2020/) ·
[Scaife & Smith 2018](https://www.nature.com/articles/s41612-018-0038-4)

---

## 3. Method families (with tooling maturity)

### 3a. Statistical / teleconnection methods

| Method | How it works | Europe use | Caveat | Tooling |
|---|---|---|---|---|
| **Composite analysis** | average European field over El Niño (or super) winters; difference vs climatology/La Niña; bootstrap significance | standard "what does a super event look like" | n≈3–5 for super events → low power | `xarray` + `regionmask` + `xskillscore` bootstrap |
| **Linear regression on ENSO index** | regress JFM NAO/T2m on Niño3.4/**RONI**, optionally lagged | baseline skill benchmark | low r; assumes linearity; nonstationary coefficients | `statsmodels`, `scikit-learn` |
| **Canonical Correlation Analysis (CCA)** | paired SST↔Europe patterns maximizing cross-correlation; project new SST | NOAA CPC operational; Mediterranean precip | needs stable covariance | `xeofs` (MCA/CCA) |
| **EOF / rotated-EOF + teleconnection indices** | extract NAO/EA/PNA modes; regress target on mediators | captures the *pathway* not raw ENSO | must predict the mediator (the hard part) | **`xeofs`** (modern), `eofs` (classic) |
| **Maximum Covariance Analysis (MCA)** | coupled SST↔Z500 covariance modes | SST→European circulation coupling | sample-limited | **`xeofs`**, `xmca` |
| **Analog / Linear Inverse Model (LIM)** | nearest historical states; LIM with model-analog error correction | strong-event analogs (2015/16 ↔ 2023/24) | tiny analog pool for super events | research code; `pyLIM`-style |
| **Causal precursor detection (PCMCI)** | response-guided causal SST→region links | **closest off-the-shelf to this exact problem** | AGPL; research-grade | **`RGCPD`** (semvijverberg) |
| **Variance inflation / RPC rescaling** | multiply ensemble-mean signal by √RPC | repair signal-to-noise for NAO | empirical fix; estimate RPC from hindcasts | `climpred` + custom |

### 3b. Dynamical seasonal forecasting (the operational engine)

Coupled atmosphere–ocean GCMs run as large ensembles to ~7 months. The pragmatic
path is the **C3S multi-system** (below) — one API, common 1° grid, bias-adjusted
anomalies. AI seasonal models (§3c) are emerging challengers.

### 3c. AI / machine-learning models

Medium-range AI models now match/beat ECMWF ENS; seasonal/ENSO-specific AI is
younger but advancing fast. **License is a first-class constraint** (several SOTA
weights are non-commercial). See §5 table.

---

## 4. Data & forecast APIs (all free / programmatic)

**Major 2024–2026 infrastructure shift to internalize:** Copernicus rebuilt onto the
Common Data Store Engine in Sep 2024. Floods/fire moved out of the CDS into a
dedicated **EWDS**. Three frontends (CDS, ADS, EWDS) share one client (`cdsapi`) but
each needs its **own base URL + own Personal Access Token**. **Require
`cdsapi >= 0.7.7`.** You must click-accept each dataset's licence once or retrieves
silently 403.

| Layer | System | Access | Python client | Auth | Free? |
|---|---|---|---|---|---|
| **ENSO state** | NOAA CPC ONI/RONI/Niño3.4 ASCII | direct HTTP GET | `pandas`/`requests` | **none** | ✅ (in starter) |
| **ENSO forecast** | IRI/CPC ENSO plume & consensus probabilities | figures + scrape tables | — | none | ✅ (no clean raw API) |
| **Seasonal (primary)** | **C3S multi-system** (ECMWF SEAS5.1, UKMO, Météo-France, DWD, CMCC, NCEP…) | CDS `seasonal-monthly-single-levels`, `seasonal-postprocessed-single-levels` (anomalies) | `cdsapi` | CDS token | ✅ |
| **Seasonal (N. America)** | NMME | IRIDL OPeNDAP `/dods` | `xarray`+`pydap` | none on `/dods` | ✅ ⚠ IRIDL→`forecast.ccsr` sunset 2026 |
| **Sub-seasonal (≤60 d)** | S2S database (11 centres) | legacy `apps.ecmwf.int` | `ecmwf-api-client` | ECMWF key | ✅ ⚠ migrating to ECDS (Apr 2026) |
| **Reanalysis (impacts baseline)** | ERA5 / **ERA5-Land (~9 km)** | CDS `reanalysis-era5-land`, `reanalysis-era5-single-levels` | `cdsapi` | CDS token | ✅ |
| **Floods** | **GloFAS** (global) / **EFAS** (Europe, LISFLOOD) | **EWDS** `cems-glofas-forecast`, `efas-forecast`, …`-seasonal` | `cdsapi` (EWDS url+token) | EWDS token | ✅ (real-time EFAS restricted; GloFAS open) |
| **Drought** | EDO/GDO (CDI, SPI, SPEI, soil-moisture, fAPAR) | JRC GeoTIFF/NetCDF + OGC WMS | `rasterio`/`xarray`/`OWSLib` | none | ✅ |
| **Heat** | ERA5-HEAT / **UTCI** | CDS `derived-utci-historical`; C3S "Thermal Trace" app | `cdsapi` | CDS token | ✅ |
| **Storms (forecast)** | ECMWF **EFI/SOT** (extreme forecast index) | charts API; open IFS | `ecmwf-opendata` | none (open data) | ✅ (full EFI via MARS) |
| **Storms (climatology)** | C3S windstorm reanalysis (footprints 1940→) | CDS `sis-european-wind-storm-reanalysis` | `cdsapi` | CDS token | ✅ |

**Europe bbox used in starter:** `[N, W, S, E] = [72, -25, 34, 45]`.

Setup links: [CDS how-to-api](https://cds.climate.copernicus.eu/how-to-api) ·
[EWDS how-to-api](https://ewds.climate.copernicus.eu/how-to-api) ·
[cdsapi](https://github.com/ecmwf/cdsapi) · [ecmwf-opendata](https://github.com/ecmwf/ecmwf-opendata) ·
[CPC indices](https://www.cpc.ncep.noaa.gov/data/) ·
[C3S multi-system description](https://confluence.ecmwf.int/display/CKB/Description+of+the+C3S+seasonal+multi-system)

---

## 5. AI / ML models — repo table (license-aware)

| Model / Tool | Repo (`org/name`) | License (code / weights) | Weights public | Task | Maturity |
|---|---|---|---|---|---|
| **Aurora** | `microsoft/aurora` | **MIT / MIT** | HF `microsoft/aurora` | foundation (weather/air-quality/wave) | research FM ✅ commercial |
| **AIFS** | `ecmwf/anemoi-core` + `ecmwf/anemoi-inference` | Apache-2.0 / **CC BY 4.0** | HF `ecmwf/aifs-single-1.0` | medium-range, ~0.25° | **operational (Feb 2025)** ✅ commercial |
| **GraphCast** | `google-deepmind/graphcast` | Apache-2.0 / **CC BY-NC-SA** | `gs://dm_graphcast` | deterministic 15-day | research, operationalized ⛔ non-commercial weights |
| **GenCast** | `google-deepmind/graphcast` (same repo) | Apache-2.0 / **CC BY-NC-SA** | `gs://dm_graphcast` | diffusion ensemble; **2025 seasonal extension reproduces ENSO wet/dry** | SOTA probabilistic ⛔ NC |
| **Pangu-Weather** | `198808xc/Pangu-Weather` | **CC BY-NC-SA** | Drive/Baidu (ONNX) | deterministic 0.25° | research ⛔ NC |
| **FuXi** | `tpys/FuXi` | CC BY-NC-SA (weights) | Zenodo (ONNX) | cascade 15-day | research ⛔ NC |
| **FengWu** | `OpenEarthLab/FengWu` | CC BY-NC-SA (weights) | OneDrive (ONNX) | medium-range >10 d | research ⛔ NC |
| **DL_ENSO (Ham 2019)** | `jeonghwan723/DL_ENSO` | **MIT** | reproducible | multi-year ENSO CNN (Niño3.4) | landmark ✅ **only commercial-safe ENSO model** |
| **3D-Geoformer** | `zhoulu327/Code_of_3D-Geoformer` | none stated | code yes, weights no | transformer 3D ENSO (~1.5 yr) | research ⚠ ask first |
| **ENSO-ASC** | `BrunoQin/ENSO-ASC` | **GPL-3.0** | code + Zenodo | ConvLSTM air-sea, 18-mo ENSO | research (copyleft) |
| **FuXi-S2S** | `tpys/FuXi-S2S` | none stated | Zenodo (ONNX) | **S2S 42-day, 11-member; +MJO skill** | near-operational ⚠ |
| **NeuralGCM** | `google-research/neuralgcm` | Apache-2.0 | yes | hybrid ML-physics; reproduces ENSO→Euro-Atlantic teleconnection | research ✅ |
| **Prithvi WxC** (+ downscaling) | `NASA-IMPACT/Prithvi-WxC` + `IBM/granite-wxc` | **MIT/Apache** | HF `ibm-nasa-geospatial/Prithvi-WxC-1.0-2300M` | weather-climate FM + **EURO-CORDEX 12× downscaling** | research, product-like ✅ |
| **CorrDiff** | `NVIDIA/physicsnemo` (`examples/weather/corrdiff`) | Apache-2.0 | Taiwan model + NIM | diffusion downscaling 25→2 km (train on CERRA) | production-leaning ✅ |
| **DiffScaler** | `DSIP-FBK/DiffScaler` | **MIT** | Zenodo (Italy) | latent-diffusion ERA5→2 km, **European** | research ✅ most forkable EU downscaler |
| **scikit-downscale** | `pangeo-data/scikit-downscale` | Apache-2.0 | n/a | statistical downscaling (BCSD/GARD/analog) | maintained ✅ |
| **ClimaX** | `microsoft/ClimaX` | **MIT** | yes (5.6°/1.4°) | ViT climate FM | research ✅ |
| **Earth2Studio** | `NVIDIA/earth2studio` | Apache-2.0 | per-ckpt | inference/ensemble/downscaling platform (runs Aurora/AIFS/FuXi/GraphCast…) | production ✅ |
| **Anemoi** | `ecmwf/anemoi-core` (+ `-datasets`,`-inference`) | Apache-2.0 | n/a | ML-NWP framework incl. **limited-area (Europe) models** | production ✅ |
| **WeatherBench 2** | `google-research/weatherbench2` | Apache-2.0 | n/a | benchmark + ERA5 ground truth (Zarr/GCS) | production ✅ |
| **ARCO-ERA5** | `google-research/arco-era5` | Apache-2.0 | `gs://gcp-public-data-arco-era5` | analysis-ready ERA5 (Zarr) | production ✅ |

**Closest published template to *this* problem:** Provenzano et al. (arXiv:2603.16312,
2026) — a CNN forecasting early-winter **NAO** from SST 1–3 months ahead, keyed on
tropical Pacific (ENSO) + North Atlantic SST. No public repo (email authors).

**Repo-name gotchas:** `ai-models` is under `ecmwf-lab` and is **archived** (use
`anemoi-inference`/`Earth2Studio`); `anemoi-models/-training/-graphs` live *inside*
`ecmwf/anemoi-core`; `NVIDIA/modulus` → renamed `physicsnemo`; `NVIDIA/earth2mip` →
inactive, use `earth2studio`.

---

## 6. Analysis & verification libraries — the stack to standardize on

All Tier-1 below are MIT/Apache/BSD (commercial-clean). Verified live 2026-06-13.

| Tier | Library (`PyPI`) | ★ | License | Role |
|---|---|---|---|---|
| **1 spine** | `pangeo-data/climpred` | 258 | MIT | seasonal/decadal forecast skill (ACC, RPSS, CRPSS, bootstrap); ENSO recipes |
| | `xarray-contrib/xskillscore` | 241 | Apache-2.0 | gridded probabilistic/deterministic scores (CRPS, Brier, reliability) |
| | `Ouranosinc/xclim` | 396 | Apache-2.0 | 500+ extreme indices (heatwave, dry-spell, frost) + bias-adjustment (`sdba`) — the European *targets* |
| | `xarray-contrib/xeofs` | 135 | MIT | EOF + rotated-EOF + **MCA/CCA** teleconnection modes (replaces eofs/xmca/pyEOF) |
| | `ecmwf/cdsapi` | 320 | Apache-2.0 | C3S seasonal + ERA5 + EWDS floods ingestion |
| | `ecmwf/ecmwf-opendata` | 323 | Apache-2.0 | free real-time IFS/AIFS + EFI |
| | `regionmask/regionmask` | 261 | MIT | mask grids to European regions (PRUDENCE/IPCC/countries) |
| | `SciTools/cartopy` | 1604 | BSD-3 | composite & skill-map plotting |
| **2 on-topic** | `semvijverberg/RGCPD` | 32 | **AGPL-3.0** | response-guided **causal** SST→European-climate precursor pipeline — *port, don't rebuild* (check AGPL) |
| | `monocongo/climate_indices` | 392 | BSD-ish | SPI / SPEI / PDSI drought indices (impact side) |
| | `nci/scores` | 217 | Apache-2.0 | rigorous metrics (FSS, Murphy diagrams) complementing xskillscore |
| | `cerfacs-globc/icclim` | 94 | Apache-2.0 | ECA&D/ETCCDI standardized European extreme indices |
| | `pangeo-data/scikit-downscale` | 195 | Apache-2.0 | statistical downscaling to local European scale |
| | `ESMValGroup/ESMValTool` | 267 | Apache-2.0 | provenance-tracked, publication-grade evaluation (ENSO/teleconnection recipes) |
| **impact** | `CLIMADA-project/climada_python` | 456 | **GPL-3.0** | translate European extremes → expected damages/risk (if project extends to loss modeling) |

**ENSO index note:** no dominant maintained library — ONI/Niño3.4/RONI are short
SST-box-anomaly calculations. The starter (`src/enso.py`) pulls them directly from
CPC; for self-computed indices use `xarray` + `regionmask` on ERA5/ERSST.

---

## 7. Recommended architecture for this project

A five-stage pipeline; the starter implements stages 1 (and stage 2/4 scaffolds).

```
(1) ENSO STATE          NOAA CPC ONI/RONI  ──►  classify super events, condition by RONI
        │                src/enso.py (✅ no auth)
        ▼
(2) SEASONAL SIGNAL     C3S multi-system (cdsapi)  +  AI: DL_ENSO / FuXi-S2S / GenCast-seasonal
        │                src/copernicus.fetch_c3s_seasonal()    ── variance-inflate the NAO
        ▼
(3) TELECONNECTION      xeofs (NAO/EA/MCA) · RGCPD (causal) · composite vs ERA5
        │                condition on vortex/SSW + QBO state
        ▼
(4) DOWNSCALE → EXTREMES  Prithvi-WxC/granite-wxc or DiffScaler (train on CERRA 5.5 km) ·
        │                  xclim indices (heatwave/dry-spell) · scikit-downscale baseline
        ▼
(5) HAZARD + VERIFY     Floods: GloFAS/EFAS (EWDS) · Drought: EDO CDI/SPI · Heat: UTCI ·
                         Storm: EFI + windstorm reanalysis │ climpred + xskillscore skill maps
```

**Design rules (from the science):**
- Output **calibrated probabilities** (tercile/quantile shifts), never point forecasts.
- Use **RONI** for event ranking & as a regression predictor in the warming era.
- **Condition on the stratosphere (vortex/SSW probability) + QBO**, not ENSO alone.
- Build composites on the **late-winter (JFM)** window; treat early winter separately.
- **Variance-inflate** dynamical NAO forecasts (signal-to-noise paradox).
- Verify against a **climatology baseline** with bootstrap significance — the bar is
  beating climatology over Europe, which is genuinely hard.
- Honest expectation: useful as a **risk-tilt / readiness** product, not a
  deterministic disaster predictor. Frame deliverables accordingly.

**Commercial-license watch (if this becomes a Bavovna product):** stick to MIT/Apache/
BSD/CC-BY (Aurora, AIFS, DL_ENSO, Prithvi-WxC, DiffScaler, CorrDiff, NeuralGCM, the
Tier-1 stack). Avoid CC-BY-NC weights (GraphCast/GenCast/Pangu/FuXi/FengWu) and check
GPL/AGPL (RGCPD, ENSO-ASC, CLIMADA, eofs).

---

## 8. Open questions / next decisions

1. **Product framing** — risk-tilt readiness dashboard vs research-grade hindcast study? Sets the verification bar.
2. **Build vs adopt for the teleconnection core** — `RGCPD` (causal, AGPL) is the closest existing pipeline; worth a spike before rebuilding.
3. **AI seasonal layer** — is GenCast's 2025 seasonal extension (NC license) acceptable for internal research, or stay commercial-clean with DL_ENSO + C3S?
4. **Downscaling target** — CERRA (5.5 km) vs EURO-CORDEX (12 km); drives the downscaler training cost.
5. **Hazard priority order** — winter cold/storms has the strongest, best-documented ENSO signal and the cleanest APIs; floods/drought/heat are higher-impact but the ENSO linkage is weaker/lagged. Suggest sequencing winter-storm first.

---

## 9. Satellite & in-situ observing systems (deep dive)

The derived indices (§1, §4) are *summaries of fields* measured by satellites and
sensor networks. Going to the observing systems themselves buys two things the
indices don't: **lead time** (precursors that move before Niño-3.4) and the ability
to **refit** the teleconnection and impact relationships to gridded data. This
section ranks the systems by value-add to *this* forecast and flags access.

**Build-first priority (value per unit effort):**
1. **Warm Water Volume (WWV)** — the single best precursor; ~6-month lead; trivial
   no-auth ASCII. ✅ *wired in `src/precursors.py`.*
2. **OISST v2.1 gridded SST** — the field behind ONI/RONI; lets us recompute indices,
   composite the "El Niño tongue", and (later) refit SST→Europe teleconnections.
   ✅ *wired in `src/satellite.py` via ERDDAP CSV.*
3. **Eurasian October snow-cover** — precursor of the *stratospheric* pathway
   (Cohen SAI); no-auth ASCII. ✅ *wired (fetch) in `src/precursors.py`.*
4. **Stratospheric vortex state (U₁₀, 60 °N)** — direct observation of the SSW
   pathway our MC models; would let us replace modelled P(SSW) with observed vortex
   state. ⏳ next.
5. **GPM/SMAP/E-OBS** — to refit the regional hazard sensitivities. ⏳ needs creds.

### 9a. ENSO source + precursors (highest value — they *lead*)

| Dataset | Platform / sensor | What it gives | Access (no-auth?) | Latency | Res. | License | Wired |
|---|---|---|---|---|---|---|---|
| **Warm Water Volume / T300** | TAO/TRITON moorings + Argo + XBT + altimetry → NCEP GODAS | upper-ocean heat content; **leads Niño-3.4 ~2 quarters** | `pmel.noaa.gov/tao/wwv/data/*.dat` — **yes** | monthly | basin index | public (cite GTMBA) | ✅ |
| **OISST v2.1** | AVHRR satellite + in-situ blend | gridded SST + **anomaly**; recompute any Niño index | NOAA CoastWatch **ERDDAP** CSV/PNG/`.nc` — **yes** | ~1 day | 0.25° | public | ✅ |
| **Niño SST regions / ONI / RONI** | derived from ERSSTv5 / OISST | the official indices | CPC ASCII — **yes** | monthly | index | public | ✅ |
| **Sea-surface height / ocean heat** | **Sentinel-6 MF, SWOT, Jason** altimetry | Kelvin-wave & recharge precursors | Copernicus Marine (CMEMS) | days | 0.25° | CMEMS (free acct) | ⏳ |
| **Subsurface T/S profiles** | **Argo** floats (~4000) | thermocline depth, WWV building blocks | Argo GDAC / Euro-Argo ERDDAP — **yes** | days | profile | public | ⏳ |
| **Tropical OLR / convection** | NOAA AVHRR/HIRS interpolated OLR | deep-convection shift; MJO input | NOAA PSL `.nc` (OPeNDAP) — **yes** | ~1 day | 2.5° | public | ⏳ |
| **MJO (RMM index)** | 850/200-hPa wind + OLR EOFs | sub-seasonal modulator of the pathway | BoM text (bot-blocked → use **NOAA PSL** / IRI mirror) | daily | index | public | ⏳ |

### 9b. Stratospheric vortex pathway (the dominant single-winter driver)

| Dataset | Platform / sensor | What it gives | Access (no-auth?) | Latency | Res. | License | Wired |
|---|---|---|---|---|---|---|---|
| **U₁₀ 60 °N / AO** | radiosondes + reanalysis (MERRA-2, ERA5) | vortex strength; SSW detection (U<0) | NASA GMAO / FU-Berlin / CPC stratosphere — **partly** | daily | level | public | ⏳ |
| **QBO (30 hPa U)** | radiosondes (Singapore) | Holton–Tan modulator | CPC `qbo.u30.index` — **yes** | monthly | index | public | ✅ |
| **Stratospheric T / vortex morphology** | **Aura-MLS**, **SABER/TIMED** | warming detection, wave activity | NASA GES DISC | days | limb | public (acct) | ⏳ |
| **Refractivity / T profiles** | **COSMIC-2 GNSS-RO** | high-vertical-res stratospheric T | UCAR CDAAC — **yes (acct)** | hours | profile | public | ⏳ |
| **Eurasian Oct snow-cover** | satellite vis/IR (IMS) → Rutgers GSL | **Snow Advance Index** → vortex precursor | `climate.rutgers.edu/.../moncov.eurasia.txt` — **yes** | monthly | regional | public | ✅ |
| **Arctic sea ice** | passive microwave (SSMIS) | Barents–Kara forcing of the vortex | NSIDC — **yes** | daily | 25 km | public | ⏳ |

### 9c. European impact validation (refit the hazard sensitivities)

| Dataset | Platform / sensor | What it gives | Access (no-auth?) | Latency | Res. | License | Wired |
|---|---|---|---|---|---|---|---|
| **E-OBS** | ECA&D station network (gridded) | the ground-truth T/precip targets over Europe | Copernicus CDS / ECA&D | daily | 0.1° | free acct | ⏳ |
| **GPM IMERG** | GPM constellation (microwave+IR) | precipitation → flood/heavy-rain refit | NASA GES DISC | ~4 h–days | 0.1° | public (acct) | ⏳ |
| **Soil moisture** | **SMAP**, **ESA CCI SM**, ASCAT | drought / antecedent wetness | NSIDC / ESA CCI | days | 9–25 km | public | ⏳ |
| **C3S wind-storm footprints** | reanalysis (1940→) | windstorm climatology for tilt calibration | CDS `sis-european-wind-storm…` | — | event | free acct | ⏳ |
| **GloFAS / EFAS** | LISFLOOD + satellite precip | flood forecasts (the impact endpoint) | **EWDS** `cems-glofas…` | daily | ~5 km | free acct | ⏳ |
| **fAPAR / NDVI, snow** | Sentinel-3 OLCI, MODIS, IMS | vegetation drought stress, snow load | Copernicus Global Land | days | 300 m–1 km | free acct | ⏳ |

**Practical notes.** OISST via ERDDAP is the easiest gridded entry point (CSV needs no
netCDF stack); add `xarray + netCDF4` only when moving to OPeNDAP/Zarr sources (PSL OLR,
ARCO-ERA5). Most NASA archives (GES DISC, NSIDC, CDAAC) are free but need an
Earthdata/UCAR login token; Copernicus (CDS/ADS/EWDS, CMEMS) each need their own free
token (see §4). The two highest-leverage *next* additions are the **observed vortex
state (U₁₀)** — to condition the MC on the real stratosphere instead of a modelled
P(SSW) — and **E-OBS/GPM** — to replace literature hazard sensitivities with a regression
fit over Europe.

---

## Appendix — primary sources

Science: Domeisen+ 2019 (Rev. Geophys.) · Brönnimann 2007 (Rev. Geophys.) ·
Ineson & Scaife 2009 (Nat. Geosci.) · Scaife & Smith 2018 (npj CAS) ·
Jiménez-Esteve & Domeisen 2020 (WCD) · Ineson et al. 2026 (Atmos. Sci. Lett.).
Indices: NOAA CPC ONI v5 & RONI pages; UCAR Climate Data Guide.
APIs: Copernicus CDS/EWDS how-to-api; C3S multi-system description (ECMWF Confluence);
NMME IRIDL; ECMWF S2S; cdsapi / ecmwf-opendata GitHub.
(Full URLs inline in §1–6.)
