"""
Flood Alert Engine
------------------
Prototype alert classification for the AI-GIS Flood Vulnerability
and Public Welfare Prioritization system.
"""

ALERT_LEVELS = {
    "NORMAL": 0,
    "WATCH": 1,
    "WARNING": 2,
    "CRITICAL": 3,
}


def classify_alert(
    flood_exposure_pct=0.0,
    vulnerability_score=0.0,
    service_gap_score=0.0,
    route_risk="LOW",
    official_alert=False,
    road_blocked=False,
):
    """Classify the current prototype emergency alert level."""

    reasons = []
    actions = []

    flood_exposure_pct = float(flood_exposure_pct or 0)
    vulnerability_score = float(vulnerability_score or 0)
    service_gap_score = float(service_gap_score or 0)
    route_risk = str(route_risk or "UNKNOWN").upper()

    # CRITICAL
    if official_alert:
        alert_level = "CRITICAL"
        reasons.append(
            "An official emergency alert has been reported."
        )

    elif road_blocked and route_risk == "HIGH":
        alert_level = "CRITICAL"
        reasons.append(
            "Road blockage and high route risk were detected."
        )

    elif flood_exposure_pct >= 50 and vulnerability_score >= 60:
        alert_level = "CRITICAL"
        reasons.append(
            "High flood exposure and high community vulnerability."
        )

    # WARNING
    elif route_risk == "HIGH":
        alert_level = "WARNING"
        reasons.append(
            "The calculated emergency route has high GIS risk."
        )

    elif flood_exposure_pct >= 30:
        alert_level = "WARNING"
        reasons.append(
            "Significant flood exposure was detected."
        )

    elif vulnerability_score >= 70:
        alert_level = "WARNING"
        reasons.append(
            "The village has a high vulnerability score."
        )

    # WATCH
    elif route_risk == "MODERATE":
        alert_level = "WATCH"
        reasons.append(
            "The calculated emergency route has moderate GIS risk."
        )

    elif flood_exposure_pct > 0:
        alert_level = "WATCH"
        reasons.append(
            "Some flood exposure was detected in the village."
        )

    elif vulnerability_score >= 50:
        alert_level = "WATCH"
        reasons.append(
            "The village has elevated vulnerability."
        )

    elif service_gap_score >= 60:
        alert_level = "WATCH"
        reasons.append(
            "The village has a significant service accessibility gap."
        )

    # NORMAL
    else:
        alert_level = "NORMAL"
        reasons.append(
            "No elevated emergency condition was detected "
            "using the supplied prototype inputs."
        )

    # ACTIONS
    if alert_level == "CRITICAL":
        actions = [
            "Follow official emergency and evacuation instructions.",
            "Avoid flooded or blocked roads.",
            "Move toward an officially designated safe location if instructed.",
            "Use emergency services when immediate assistance is required.",
        ]

    elif alert_level == "WARNING":
        actions = [
            "Check current official emergency information.",
            "Avoid flooded or unsafe roads.",
            "Prepare for possible evacuation.",
            "Reassess the route if conditions change.",
        ]

    elif alert_level == "WATCH":
        actions = [
            "Monitor official emergency information.",
            "Avoid entering visibly flooded roads.",
            "Keep evacuation options available.",
            "Reassess conditions if rainfall or flooding increases.",
        ]

    else:
        actions = [
            "Continue monitoring official emergency information.",
            "Avoid flooded or visibly unsafe roads.",
            "Reassess conditions if the situation changes.",
        ]

    return {
        "alert_level": alert_level,
        "alert_priority": ALERT_LEVELS[alert_level],
        "reasons": reasons,
        "recommended_actions": actions,
        "official_alert_received": official_alert,
        "road_blocked": road_blocked,
        "decision_support_only": True,
    }


def print_alert(alert):
    """Display the alert in the terminal."""

    print()
    print("=" * 70)
    print("FLOOD ALERT ENGINE")
    print("=" * 70)

    print()
    print("ALERT LEVEL")
    print(f"Status: {alert['alert_level']}")
    print(f"Priority: {alert['alert_priority']}")

    print()
    print("REASONS")

    for reason in alert["reasons"]:
        print(f"- {reason}")

    print()
    print("RECOMMENDED ACTIONS")

    for index, action in enumerate(
        alert["recommended_actions"],
        start=1
    ):
        print(f"{index}. {action}")

    print()
    print("DATA STATUS")
    print(
        f"Official alert received: "
        f"{alert['official_alert_received']}"
    )
    print(
        f"Road blocked: "
        f"{alert['road_blocked']}"
    )

    print()
    print("Decision-support prototype: YES")

    print(
        "This alert does NOT replace official "
        "disaster warnings or evacuation orders."
    )

    print("=" * 70)


if __name__ == "__main__":

    alert = classify_alert(
        flood_exposure_pct=5.278738428,
        vulnerability_score=34.01,
        service_gap_score=54.681257349541376,
        route_risk="LOW",
        official_alert=False,
        road_blocked=False,
    )

    print_alert(alert)