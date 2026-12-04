"""
SACHET / NDMA live CAP alert integration.

Official source:
https://sachet.ndma.gov.in/

The SACHET CAP integration guide specifies:
- CAP XML endpoint
- ETag based caching
- HTTP 200 when content changes
- HTTP 304 when content is unchanged

Environment variable:
    SACHET_CAP_IDENTIFIER

Example:
    SACHET_CAP_IDENTIFIER=your_identifier_here
"""

from __future__ import annotations

import os
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Any, Optional

import requests
from dotenv import load_dotenv

load_dotenv()


# -------------------------------------------------------------------
# CONFIGURATION
# -------------------------------------------------------------------

SACHET_HOME_URL = "https://sachet.ndma.gov.in/"
SACHET_RSS_URL = "https://sachet.ndma.gov.in/CapFeed"

SACHET_CAP_URL = (
    "https://sachet.ndma.gov.in/"
    "cap_public_website/FetchXMLFile"
)

SACHET_IDENTIFIER = os.getenv("SACHET_CAP_IDENTIFIER", "").strip()

REQUEST_TIMEOUT = int(os.getenv("SACHET_TIMEOUT", "15"))

CACHE_TTL_SECONDS = int(
    os.getenv("SACHET_CACHE_TTL_SECONDS", "300")
)


# -------------------------------------------------------------------
# SIMPLE IN-MEMORY CACHE
# -------------------------------------------------------------------

_CACHE: dict[str, Any] = {
    "xml": None,
    "etag": None,
    "timestamp": 0.0,
    "last_result": None,
}


# -------------------------------------------------------------------
# DATA MODEL
# -------------------------------------------------------------------

@dataclass
class SachetAlert:
    identifier: Optional[str] = None
    sender: Optional[str] = None
    sent: Optional[str] = None
    status: Optional[str] = None
    msg_type: Optional[str] = None
    scope: Optional[str] = None

    category: Optional[str] = None
    event: Optional[str] = None
    urgency: Optional[str] = None
    severity: Optional[str] = None
    certainty: Optional[str] = None

    headline: Optional[str] = None
    description: Optional[str] = None
    instruction: Optional[str] = None

    area_desc: Optional[str] = None
    effective: Optional[str] = None
    expires: Optional[str] = None

    source: str = "NDMA SACHET"


# -------------------------------------------------------------------
# XML HELPERS
# -------------------------------------------------------------------

def _strip_namespace(tag: str) -> str:
    """
    Convert:
        {namespace}headline
    into:
        headline
    """
    if "}" in tag:
        return tag.split("}", 1)[1]

    return tag


def _children_dict(element: ET.Element) -> dict[str, str]:
    """
    Extract direct child values from a CAP XML element.
    """
    result: dict[str, str] = {}

    for child in element:
        key = _strip_namespace(child.tag)

        if child.text:
            result[key] = child.text.strip()
        else:
            result[key] = ""

    return result


def _find_first(root: ET.Element, tag_name: str) -> Optional[ET.Element]:
    """
    Find the first element with a namespace-independent tag name.
    """
    for element in root.iter():
        if _strip_namespace(element.tag) == tag_name:
            return element

    return None


def _find_text(root: ET.Element, tag_name: str) -> Optional[str]:
    """
    Find first matching XML element and return its text.
    """
    element = _find_first(root, tag_name)

    if element is None:
        return None

    if element.text:
        return element.text.strip()

    return None


# -------------------------------------------------------------------
# CAP PARSER
# -------------------------------------------------------------------

def parse_cap_xml(xml_text: str) -> list[SachetAlert]:
    """
    Parse CAP XML into SachetAlert objects.

    Supports:
        <alert>
            <identifier>
            <sender>
            <sent>
            <status>
            <msgType>
            <scope>

            <info>
                <category>
                <event>
                <urgency>
                <severity>
                <certainty>
                <headline>
                <description>
                <instruction>
                <effective>
                <expires>

                <area>
                    <areaDesc>
    """

    if not xml_text or not xml_text.strip():
        return []

    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return []

    alerts: list[SachetAlert] = []

    # A CAP document normally contains one <alert>.
    # Some feeds can return multiple alert documents.
    alert_nodes = [
        element
        for element in root.iter()
        if _strip_namespace(element.tag) == "alert"
    ]

    if not alert_nodes:
        alert_nodes = [root]

    for alert_node in alert_nodes:

        base = _children_dict(alert_node)

        info_nodes = [
            element
            for element in alert_node
            if _strip_namespace(element.tag) == "info"
        ]

        if not info_nodes:
            info_nodes = [alert_node]

        for info in info_nodes:

            info_data = _children_dict(info)

            # Find <area>
            area_desc = None

            for child in info:
                if _strip_namespace(child.tag) == "area":
                    area_desc = _find_text(
                        child,
                        "areaDesc"
                    )
                    break

            alert = SachetAlert(
                identifier=base.get("identifier"),
                sender=base.get("sender"),
                sent=base.get("sent"),
                status=base.get("status"),
                msg_type=base.get("msgType"),
                scope=base.get("scope"),

                category=info_data.get("category"),
                event=info_data.get("event"),
                urgency=info_data.get("urgency"),
                severity=info_data.get("severity"),
                certainty=info_data.get("certainty"),

                headline=info_data.get("headline"),
                description=info_data.get("description"),
                instruction=info_data.get("instruction"),

                area_desc=area_desc,
                effective=info_data.get("effective"),
                expires=info_data.get("expires"),
            )

            alerts.append(alert)

    return alerts


# -------------------------------------------------------------------
# DISTRICT MATCHING
# -------------------------------------------------------------------

def _normalise(value: Optional[str]) -> str:
    if not value:
        return ""

    return (
        value
        .lower()
        .strip()
        .replace(",", " ")
        .replace("-", " ")
        .replace("_", " ")
    )


def alert_matches_district(
    alert: SachetAlert,
    district: str,
) -> bool:
    """
    Simple text-based district matching.

    This is intentionally conservative:
    it checks area description, headline and description.

    It does NOT claim geographic containment.
    """

    target = _normalise(district)

    if not target:
        return False

    searchable = " ".join(
        [
            _normalise(alert.area_desc),
            _normalise(alert.headline),
            _normalise(alert.description),
        ]
    )

    return target in searchable


# -------------------------------------------------------------------
# FETCH CAP XML
# -------------------------------------------------------------------

def fetch_sachet_cap(
    force_refresh: bool = False,
) -> dict[str, Any]:
    """
    Fetch SACHET CAP XML using ETag caching.

    Returns a structured result:

    {
        "status": "SUCCESS",
        "http_status": 200,
        "alerts": [...],
        "etag": "...",
        "last_updated": "...",
        "source": "...",
    }

    If no identifier is configured:

    {
        "status": "NOT_CONFIGURED"
    }
    """

    if not SACHET_IDENTIFIER:

        return {
            "status": "NOT_CONFIGURED",
            "message": (
                "SACHET_CAP_IDENTIFIER is not configured. "
                "Obtain the identifier from the SACHET "
                "agency/RSS integration configuration."
            ),
            "source": SACHET_HOME_URL,
            "rss_url": SACHET_RSS_URL,
            "alerts": [],
        }

    now = time.time()

    # Reuse recent result.
    if (
        not force_refresh
        and _CACHE["last_result"] is not None
        and now - _CACHE["timestamp"] < CACHE_TTL_SECONDS
    ):
        return _CACHE["last_result"]

    params = {
        "identifier": SACHET_IDENTIFIER
    }

    headers = {
        "User-Agent": (
            "AI-GIS-Flood-Vulnerability-Prototype/1.0"
        ),
        "Accept": "application/xml,text/xml,*/*",
    }

    # Important:
    # Send previous ETag to allow HTTP 304.
    if _CACHE["etag"]:
        headers["If-None-Match"] = _CACHE["etag"]

    try:

        response = requests.get(
            SACHET_CAP_URL,
            params=params,
            headers=headers,
            timeout=REQUEST_TIMEOUT,
        )

        # -----------------------------------------------------------
        # 304 = unchanged
        # -----------------------------------------------------------

        if response.status_code == 304:

            result = _CACHE["last_result"]

            if result:
                result = dict(result)
                result["status"] = "UNCHANGED"
                result["http_status"] = 304
                result["checked_at"] = (
                    datetime.now(timezone.utc).isoformat()
                )

                _CACHE["last_result"] = result
                _CACHE["timestamp"] = now

                return result

            return {
                "status": "UNCHANGED",
                "http_status": 304,
                "alerts": [],
                "source": SACHET_CAP_URL,
            }

        response.raise_for_status()

        xml_text = response.text

        etag = response.headers.get("ETag")

        alerts = parse_cap_xml(xml_text)

        result = {
            "status": "SUCCESS",
            "http_status": response.status_code,
            "alerts": [
                asdict(alert)
                for alert in alerts
            ],
            "alert_count": len(alerts),
            "etag": etag,
            "last_updated": datetime.now(
                timezone.utc
            ).isoformat(),
            "checked_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "source": SACHET_CAP_URL,
            "rss_url": SACHET_RSS_URL,
        }

        _CACHE["xml"] = xml_text
        _CACHE["etag"] = etag
        _CACHE["timestamp"] = now
        _CACHE["last_result"] = result

        return result

    except requests.RequestException as exc:

        return {
            "status": "UNAVAILABLE",
            "http_status": getattr(
                getattr(exc, "response", None),
                "status_code",
                None,
            ),
            "message": str(exc),
            "alerts": [],
            "source": SACHET_CAP_URL,
            "rss_url": SACHET_RSS_URL,
            "checked_at": datetime.now(
                timezone.utc
            ).isoformat(),
        }

    except Exception as exc:

        return {
            "status": "ERROR",
            "message": str(exc),
            "alerts": [],
            "source": SACHET_CAP_URL,
            "checked_at": datetime.now(
                timezone.utc
            ).isoformat(),
        }


# -------------------------------------------------------------------
# GET DISTRICT ALERTS
# -------------------------------------------------------------------

def get_sachet_alerts(
    district: Optional[str] = None,
    force_refresh: bool = False,
) -> dict[str, Any]:
    """
    Get SACHET alerts.

    If district is supplied, only text-matched alerts
    mentioning that district are returned.
    """

    result = fetch_sachet_cap(
        force_refresh=force_refresh
    )

    alerts = result.get("alerts", [])

    if district:

        matched = []

        for alert_dict in alerts:

            alert = SachetAlert(
                **{
                    key: value
                    for key, value in alert_dict.items()
                    if key in SachetAlert.__dataclass_fields__
                }
            )

            if alert_matches_district(
                alert,
                district,
            ):
                matched.append(alert_dict)

        result = dict(result)
        result["all_alert_count"] = len(alerts)
        result["matched_alert_count"] = len(matched)
        result["alerts"] = matched

    return result


# -------------------------------------------------------------------
# SIMPLE TEST
# -------------------------------------------------------------------

if __name__ == "__main__":

    print("=" * 60)
    print("SACHET / NDMA CAP TEST")
    print("=" * 60)

    result = get_sachet_alerts(
        district="Chandrapur",
        force_refresh=True,
    )

    print("STATUS :", result.get("status"))
    print("SOURCE :", result.get("source"))
    print(
        "ALERTS :",
        result.get("matched_alert_count",
                   result.get("alert_count", 0)),
    )

    for alert in result.get("alerts", []):

        print("\n--- ALERT ---")
        print("Event     :", alert.get("event"))
        print("Severity  :", alert.get("severity"))
        print("Urgency   :", alert.get("urgency"))
        print("Certainty :", alert.get("certainty"))
        print("Headline  :", alert.get("headline"))
        print("Area      :", alert.get("area_desc"))
        print("Expires   :", alert.get("expires"))