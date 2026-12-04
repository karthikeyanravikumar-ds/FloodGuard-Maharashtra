"""Live IMD CAP/RSS district-alert reader for the flood emergency prototype.

Source: IMD CAP feed published through the official IMD portal.
The returned severity is kept separate from the project's prototype alert level.
"""
from __future__ import annotations

from datetime import datetime, timezone
import xml.etree.ElementTree as ET

import requests

IMD_CAP_RSS_URL = "https://cap-sources.s3.amazonaws.com/in-imd-en/rss.xml"
TIMEOUT_SECONDS = 12


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()


def _text(parent, name: str, default: str = "") -> str:
    if parent is None:
        return default
    for child in list(parent):
        if _local_name(child.tag) == name.lower():
            return (child.text or "").strip()
    return default


def _parse_time(value: str):
    if not value:
        return None
    value = value.strip()
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _district_match(alert: dict, district: str) -> bool:
    target = " ".join(str(district).lower().split())
    haystack = " ".join(
        str(alert.get(k, "")).lower()
        for k in ("area", "headline", "event", "description", "title")
    )
    return target in haystack


def fetch_imd_district_alerts(district: str) -> dict:
    """Fetch current IMD CAP alerts and filter them for one district.

    Returns a stable result even when the feed is unavailable, so the
    emergency dashboard can continue using its GIS-based prototype rules.
    """
    result = {
        "status": "UNAVAILABLE",
        "source": "IMD CAP RSS",
        "source_url": IMD_CAP_RSS_URL,
        "district": district,
        "fetched_at_utc": datetime.now(timezone.utc).isoformat(),
        "alerts": [],
        "message": "IMD alert feed unavailable.",
    }

    try:
        response = requests.get(
            IMD_CAP_RSS_URL,
            timeout=TIMEOUT_SECONDS,
            headers={"User-Agent": "Flood-Welfare-AI/1.0"},
        )
        response.raise_for_status()
        root = ET.fromstring(response.content)
    except Exception as exc:
        result["message"] = f"IMD feed request failed: {exc}"
        return result

    parsed = []
    for item in root.iter():
        if _local_name(item.tag) != "item":
            continue
        title = _text(item, "title")
        description = _text(item, "description")
        link = _text(item, "link")
        pub_date = _text(item, "pubDate")

        # CAP feeds can expose structured alert data in namespaced elements.
        fields = {}
        for child in item.iter():
            key = _local_name(child.tag)
            value = (child.text or "").strip()
            if value and key not in fields:
                fields[key] = value

        alert = {
            "title": title,
            "headline": fields.get("headline", title),
            "event": fields.get("event", ""),
            "area": fields.get("areadesc", fields.get("area", "")),
            "severity": fields.get("severity", ""),
            "urgency": fields.get("urgency", ""),
            "certainty": fields.get("certainty", ""),
            "description": fields.get("description", description),
            "effective": fields.get("effective", ""),
            "expires": fields.get("expires", ""),
            "pub_date": pub_date,
            "link": link,
        }
        if _district_match(alert, district):
            parsed.append(alert)

    result["status"] = "SUCCESS"
    result["alerts"] = parsed[:10]
    result["message"] = (
        f"{len(parsed)} current IMD alert(s) matched {district}."
        if parsed
        else f"No current IMD CAP alert matched {district}."
    )
    return result


def imd_severity_to_prototype_level(severity: str) -> str:
    """Map CAP severity to the project's alert vocabulary.

    This is a project translation, not an official IMD equivalence.
    """
    value = str(severity or "").strip().lower()
    return {
        "extreme": "CRITICAL",
        "severe": "WARNING",
        "moderate": "WATCH",
        "minor": "WATCH",
    }.get(value, "UNKNOWN")


def get_strongest_imd_alert(result: dict) -> dict | None:
    alerts = result.get("alerts", []) if isinstance(result, dict) else []
    if not alerts:
        return None
    order = {"extreme": 4, "severe": 3, "moderate": 2, "minor": 1}
    return max(alerts, key=lambda a: order.get(str(a.get("severity", "")).lower(), 0))