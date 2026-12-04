"""
Central Water Commission (CWC) flood intelligence integration.

Official CWC sources:

Flood Forecasting System:
https://ffs.india-water.gov.in/

Advisory Flood Forecast:
https://aff.india-water.gov.in/

CWC classifies flood situations using:
- Above Normal Flood
- Severe Flood
- Extreme Flood

This module deliberately does NOT fabricate station-level
water levels when a public API/data endpoint is unavailable.

It provides:
- official source availability
- portal metadata
- configurable station data support
- configurable JSON/API support
- CWC classification helper
"""

from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any, Optional

import requests
from dotenv import load_dotenv

load_dotenv()


# -------------------------------------------------------------------
# OFFICIAL SOURCES
# -------------------------------------------------------------------

CWC_FLOOD_FORECAST_URL = (
    "https://ffs.india-water.gov.in/"
)

CWC_ADVISORY_FORECAST_URL = (
    "https://aff.india-water.gov.in/"
)

CWC_MAIN_URL = (
    "https://www.cwc.gov.in/"
)

REQUEST_TIMEOUT = int(
    os.getenv("CWC_TIMEOUT", "15")
)


# Optional endpoint.

# Keep this empty unless you have a documented/public
# machine-readable CWC endpoint.
CWC_API_URL = os.getenv(
    "CWC_API_URL",
    "",
).strip()


# -------------------------------------------------------------------
# STUDY AREA
# -------------------------------------------------------------------

STUDY_DISTRICTS = {
    "gadchiroli",
    "chandrapur",
    "bhandara",
}


# CWC stations relevant to the project's study region.
#
# These are metadata references only.
# Do not treat them as current observations unless
# actual current CWC data is successfully retrieved.

STUDY_REGION_STATIONS = [
    {
        "station": "Bamni",
        "district": "Chandrapur",
        "state": "Maharashtra",
        "river": None,
    },
    {
        "station": "Ghugus",
        "district": "Chandrapur",
        "state": "Maharashtra",
        "river": None,
    },
    {
        "station": "Mirdapalli",
        "district": "Gadchiroli",
        "state": "Maharashtra",
        "river": None,
    },
]


# -------------------------------------------------------------------
# HTTP HELPERS
# -------------------------------------------------------------------

def _request(
    url: str,
    params: Optional[dict[str, Any]] = None,
) -> requests.Response:

    headers = {
        "User-Agent": (
            "AI-GIS-Flood-Vulnerability-Prototype/1.0"
        ),
        "Accept": (
            "application/json,text/html,"
            "application/xml,text/xml,*/*"
        ),
    }

    response = requests.get(
        url,
        params=params,
        headers=headers,
        timeout=REQUEST_TIMEOUT,
    )

    response.raise_for_status()

    return response


# -------------------------------------------------------------------
# PORTAL STATUS
# -------------------------------------------------------------------

def check_cwc_portals() -> dict[str, Any]:
    """
    Check whether the official CWC portals are reachable.

    This does NOT mean that current station data has been
    successfully retrieved.
    """

    checked_at = datetime.now(
        timezone.utc
    ).isoformat()

    result = {
        "status": "UNKNOWN",
        "checked_at": checked_at,
        "source": CWC_MAIN_URL,
        "flood_forecast_url": CWC_FLOOD_FORECAST_URL,
        "advisory_forecast_url": CWC_ADVISORY_FORECAST_URL,
        "flood_forecast_reachable": False,
        "advisory_forecast_reachable": False,
    }

    # ---------------------------------------------------------------
    # Flood Forecasting System
    # ---------------------------------------------------------------

    try:

        response = _request(
            CWC_FLOOD_FORECAST_URL
        )

        result["flood_forecast_reachable"] = (
            response.status_code == 200
        )

    except requests.RequestException as exc:

        result["flood_forecast_error"] = str(exc)

    # ---------------------------------------------------------------
    # Advisory Forecast
    # ---------------------------------------------------------------

    try:

        response = _request(
            CWC_ADVISORY_FORECAST_URL
        )

        result["advisory_forecast_reachable"] = (
            response.status_code == 200
        )

    except requests.RequestException as exc:

        result["advisory_forecast_error"] = str(exc)

    # ---------------------------------------------------------------
    # Overall status
    # ---------------------------------------------------------------

    if (
        result["flood_forecast_reachable"]
        or result["advisory_forecast_reachable"]
    ):
        result["status"] = "CONNECTED"

    else:
        result["status"] = "UNAVAILABLE"

    return result


# -------------------------------------------------------------------
# OPTIONAL API FETCH
# -------------------------------------------------------------------

def fetch_cwc_api(
    params: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    """
    Fetch a documented machine-readable CWC endpoint.

    Set:

        CWC_API_URL=https://...

    in .env only when you have a valid CWC API/data endpoint.

    This function intentionally refuses to invent an endpoint.
    """

    if not CWC_API_URL:

        return {
            "status": "NOT_CONFIGURED",
            "message": (
                "CWC_API_URL is not configured. "
                "The official CWC portals are available, "
                "but no machine-readable API endpoint has "
                "been configured for this prototype."
            ),
            "source": CWC_FLOOD_FORECAST_URL,
            "advisory_source": CWC_ADVISORY_FORECAST_URL,
            "data": [],
        }

    try:

        response = _request(
            CWC_API_URL,
            params=params,
        )

        content_type = (
            response.headers.get(
                "content-type",
                "",
            ).lower()
        )

        if "json" in content_type:

            data = response.json()

        else:

            data = response.text

        return {
            "status": "SUCCESS",
            "http_status": response.status_code,
            "source": CWC_API_URL,
            "retrieved_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "data": data,
        }

    except requests.RequestException as exc:

        return {
            "status": "UNAVAILABLE",
            "source": CWC_API_URL,
            "message": str(exc),
            "data": [],
        }

    except Exception as exc:

        return {
            "status": "ERROR",
            "source": CWC_API_URL,
            "message": str(exc),
            "data": [],
        }


# -------------------------------------------------------------------
# CWC FLOOD CLASSIFICATION
# -------------------------------------------------------------------

def classify_cwc_flood_level(
    water_level: Optional[float],
    warning_level: Optional[float],
    danger_level: Optional[float],
    highest_flood_level: Optional[float],
) -> str:
    """
    Classify a CWC station observation.

    IMPORTANT:
    Values must come from an official CWC observation/forecast.

    Classification follows CWC terminology:

        Normal
        Above Normal Flood
        Severe Flood
        Extreme Flood
    """

    if water_level is None:

        return "UNKNOWN"

    if (
        highest_flood_level is not None
        and water_level >= highest_flood_level
    ):
        return "EXTREME FLOOD"

    if (
        danger_level is not None
        and water_level >= danger_level
    ):
        return "SEVERE FLOOD"

    if (
        warning_level is not None
        and water_level >= warning_level
    ):
        return "ABOVE NORMAL FLOOD"

    return "NORMAL"


# -------------------------------------------------------------------
# STUDY AREA STATION METADATA
# -------------------------------------------------------------------

def get_study_region_stations() -> list[dict[str, Any]]:
    """
    Return CWC station metadata relevant to the
    project's current study region.
    """

    return STUDY_REGION_STATIONS.copy()


# -------------------------------------------------------------------
# DISTRICT FILTER
# -------------------------------------------------------------------

def get_cwc_context(
    district: Optional[str] = None,
) -> dict[str, Any]:
    """
    Return CWC flood intelligence context for the dashboard.

    If district is supplied, relevant station metadata
    is filtered to that district.
    """

    portal_status = check_cwc_portals()

    stations = get_study_region_stations()

    if district:

        district_normalized = (
            district.strip().lower()
        )

        stations = [
            station
            for station in stations
            if station["district"].lower()
            == district_normalized
        ]

    api_result = fetch_cwc_api()

    return {
        "status": portal_status["status"],
        "checked_at": portal_status["checked_at"],

        "source": CWC_MAIN_URL,

        "flood_forecast_url": (
            CWC_FLOOD_FORECAST_URL
        ),

        "advisory_forecast_url": (
            CWC_ADVISORY_FORECAST_URL
        ),

        "flood_forecast_reachable": (
            portal_status[
                "flood_forecast_reachable"
            ]
        ),

        "advisory_forecast_reachable": (
            portal_status[
                "advisory_forecast_reachable"
            ]
        ),

        "district": district,

        "stations": stations,

        "api_status": api_result.get(
            "status"
        ),

        # Only populated when a documented
        # CWC API has been configured.
        "observations": api_result.get(
            "data",
            [],
        ),

        "message": (
            "CWC official flood-forecasting "
            "portals checked. Station-level "
            "observations are shown only when "
            "official machine-readable data "
            "is configured."
        ),
    }


# -------------------------------------------------------------------
# DASHBOARD SUMMARY
# -------------------------------------------------------------------

def get_cwc_summary(
    district: Optional[str] = None,
) -> dict[str, Any]:
    """
    Small dashboard-friendly result.
    """

    context = get_cwc_context(
        district=district
    )

    if context["status"] == "CONNECTED":

        portal_status = "CONNECTED"

    else:

        portal_status = "UNAVAILABLE"

    return {
        "source": "Central Water Commission",
        "status": portal_status,
        "district": district,

        "stations_count": len(
            context["stations"]
        ),

        "stations": context["stations"],

        "observations_available": bool(
            context["observations"]
        ),

        "flood_forecast_url": (
            context["flood_forecast_url"]
        ),

        "advisory_forecast_url": (
            context["advisory_forecast_url"]
        ),

        "checked_at": context["checked_at"],
    }


# -------------------------------------------------------------------
# TEST
# -------------------------------------------------------------------

if __name__ == "__main__":

    print("=" * 65)
    print("CWC FLOOD INTELLIGENCE TEST")
    print("=" * 65)

    result = get_cwc_summary(
        district="Chandrapur"
    )

    print(
        "STATUS:",
        result["status"]
    )

    print(
        "DISTRICT:",
        result["district"]
    )

    print(
        "STATIONS:",
        result["stations_count"]
    )

    print(
        "OBSERVATIONS:",
        result["observations_available"]
    )

    print(
        "FLOOD FORECAST:",
        result["flood_forecast_url"]
    )

    print(
        "ADVISORY:",
        result["advisory_forecast_url"]
    )

    print(
        "CHECKED:",
        result["checked_at"]
    )

    print("\nSTATIONS:")

    for station in result["stations"]:

        print(
            f"- {station['station']} "
            f"({station['district']})"
        )