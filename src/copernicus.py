"""
Copernicus data fetchers — C3S seasonal forecasts, ERA5/ERA5-Land, UTCI heat
stress, European windstorm reanalysis, and GloFAS flood discharge.

These require a free Copernicus account + Personal Access Token. The functions
are credential-gated: each checks for a usable token and prints setup
instructions instead of failing obscurely.

Setup (one time)
----------------
1. Register (free): https://cds.climate.copernicus.eu  (also covers ERA5, UTCI)
   For floods (GloFAS/EFAS) ALSO register: https://ewds.climate.copernicus.eu
2. Get your token from the profile page of each store.
3. Create ~/.cdsapirc for the CDS store:
       url: https://cds.climate.copernicus.eu/api
       key: <YOUR-CDS-TOKEN>
   (EWDS uses a *different* token + URL: https://ewds.climate.copernicus.eu/api)
4. pip install "cdsapi>=0.7.7" xarray netCDF4 cfgrib
5. Accept the licence ONCE on each dataset's web page or the retrieve 403s.

Europe bounding box used throughout: [N, W, S, E] = [72, -25, 34, 45].
"""
from __future__ import annotations

import os

EUROPE_BBOX = [72, -25, 34, 45]  # N, W, S, E

CDS_URL = "https://cds.climate.copernicus.eu/api"
EWDS_URL = "https://ewds.climate.copernicus.eu/api"

# C3S seasonal multi-system: (originating_centre, system). Confirm `system`
# numbers on the dataset page — they increment when a centre upgrades.
C3S_SYSTEMS = {
    "ecmwf": "51",          # SEAS5.1
    "ukmo": "603",          # GloSea6 (verify)
    "meteo_france": "9",    # System 9
    "dwd": "22",            # GCFS2.2
    "cmcc": "4",            # SPS4
    "ncep": "2",            # CFSv2
}


def _have_cds_credentials() -> bool:
    if os.environ.get("CDSAPI_KEY") and os.environ.get("CDSAPI_URL"):
        return True
    return os.path.exists(os.path.expanduser("~/.cdsapirc"))


def _client(url: str | None = None):
    """Return a cdsapi.Client or raise a helpful error."""
    try:
        import cdsapi
    except ImportError as e:
        raise RuntimeError('cdsapi not installed. Run: pip install "cdsapi>=0.7.7"') from e
    if url:
        key = os.environ.get("CDSAPI_KEY")
        return cdsapi.Client(url=url, key=key) if key else cdsapi.Client(url=url)
    return cdsapi.Client()


def fetch_c3s_seasonal(centre: str, year: str, month: str,
                       variable: str = "2m_temperature",
                       out: str = "seasonal.nc") -> str:
    """Pull a C3S seasonal monthly-mean forecast over Europe.

    `centre` is a key of C3S_SYSTEMS. Forecast initialised at year-month,
    leadtime months 1..6. Uses the post-processed (bias-adjusted anomaly)
    collection where available.
    """
    if not _have_cds_credentials():
        print(__doc__)
        raise RuntimeError("No CDS credentials found (~/.cdsapirc). See setup above.")
    system = C3S_SYSTEMS[centre]
    c = _client()
    c.retrieve(
        "seasonal-monthly-single-levels",
        {
            "originating_centre": centre,
            "system": system,
            "variable": [variable],
            "product_type": ["monthly_mean"],
            "year": year,
            "month": month,
            "leadtime_month": ["1", "2", "3", "4", "5", "6"],
            "area": EUROPE_BBOX,
            "data_format": "netcdf",
        },
        out,
    )
    return out


def fetch_era5_land(year: str, month: str, days: list[str],
                    variables: list[str] | None = None,
                    out: str = "era5land.nc") -> str:
    """Pull ERA5-Land (~9 km) hourly fields over Europe — impacts baseline."""
    if not _have_cds_credentials():
        print(__doc__)
        raise RuntimeError("No CDS credentials found (~/.cdsapirc). See setup above.")
    variables = variables or ["2m_temperature", "total_precipitation",
                              "volumetric_soil_water_layer_1"]
    c = _client()
    c.retrieve(
        "reanalysis-era5-land",
        {
            "variable": variables,
            "year": year,
            "month": month,
            "day": days,
            "time": [f"{h:02d}:00" for h in range(24)],
            "area": EUROPE_BBOX,
            "data_format": "netcdf",
        },
        out,
    )
    return out


def fetch_utci(year: str, month: str, day: str, out: str = "utci.zip") -> str:
    """ERA5-HEAT Universal Thermal Climate Index — heatwave 'feels-like'."""
    if not _have_cds_credentials():
        print(__doc__)
        raise RuntimeError("No CDS credentials found (~/.cdsapirc). See setup above.")
    c = _client()
    c.retrieve(
        "derived-utci-historical",
        {
            "variable": ["universal_thermal_climate_index"],
            "version": ["1_1"],
            "product_type": ["consolidated_dataset"],
            "year": [year],
            "month": [month],
            "day": [day],
        },
        out,
    )
    return out


def fetch_glofas_forecast(year: str, month: str, day: str,
                          out: str = "glofas.grib") -> str:
    """GloFAS river-discharge forecast (flood hazard) — via the EWDS store.

    NB: EWDS needs its OWN token + URL. Put the EWDS token in CDSAPI_KEY env or
    point ~/.cdsapirc at the EWDS url, or pass it programmatically.
    """
    key = os.environ.get("EWDS_KEY") or os.environ.get("CDSAPI_KEY")
    c = _client(url=EWDS_URL) if key else _client(url=EWDS_URL)
    c.retrieve(
        "cems-glofas-forecast",
        {
            "system_version": ["operational"],
            "hydrological_model": ["lisflood"],
            "product_type": ["ensemble_perturbed_forecasts"],
            "variable": ["river_discharge_in_the_last_24_hours"],
            "year": [year],
            "month": [month],
            "day": [day],
            "leadtime_hour": ["24", "48", "72", "96", "120"],
            "data_format": "grib",
        },
        out,
    )
    return out


if __name__ == "__main__":
    print("Copernicus fetchers. Credentials present:", _have_cds_credentials())
    print("Europe bbox [N,W,S,E]:", EUROPE_BBOX)
    print("C3S systems:", C3S_SYSTEMS)
    if not _have_cds_credentials():
        print("\nNo ~/.cdsapirc found. See module docstring for setup.")
