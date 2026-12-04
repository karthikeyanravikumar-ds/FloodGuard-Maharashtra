"""
AI-GIS Emergency Response Pipeline
-----------------------------------

Integrates:

1. Village vulnerability context
2. Flood alert engine
3. Emergency facility selection
4. Flood-aware route engine
5. Citizen emergency guidance

This is a decision-support prototype.
It does NOT provide official safety clearance.
"""

from src.emergency_decision_engine import (
    generate_emergency_decision
)

from src.emergency_guidance import (
    generate_emergency_guidance
)

from src.alert_engine import (
    classify_alert
)


def run_emergency_pipeline(
    village_name,
    district,
    facility_name,
    official_alert=False,
    road_blocked=False,
):
    """
    Run the complete emergency decision-support pipeline.
    """

    # ---------------------------------------------------------
    # STEP 1 — Emergency decision
    # ---------------------------------------------------------

    decision = generate_emergency_decision(
        village_name=village_name,
        district=district,
        facility_name=facility_name,
    )

    village = decision.get("village", {})
    route = decision.get("route", {})

    # ---------------------------------------------------------
    # STEP 2 — Extract village risk information
    # ---------------------------------------------------------

    flood_exposure_pct = village.get(
        "flood_exposure_pct",
        0
    )

    vulnerability_score = village.get(
        "vulnerability_score",
        0
    )

    service_gap_score = village.get(
        "service_gap_score",
        0
    )

    route_risk = route.get(
        "route_risk",
        "UNKNOWN"
    )

    # ---------------------------------------------------------
    # STEP 3 — Alert classification
    # ---------------------------------------------------------

    alert = classify_alert(
        flood_exposure_pct=flood_exposure_pct,
        vulnerability_score=vulnerability_score,
        service_gap_score=service_gap_score,
        route_risk=route_risk,
        official_alert=official_alert,
        road_blocked=road_blocked,
    )

    # ---------------------------------------------------------
    # STEP 4 — Citizen guidance
    # ---------------------------------------------------------

    guidance = generate_emergency_guidance(
        decision
    )

    # ---------------------------------------------------------
    # STEP 5 — Combined result
    # ---------------------------------------------------------

    return {
        "village": village,
        "facility": decision.get(
            "facility",
            {}
        ),
        "route": route,
        "alert": alert,
        "guidance": guidance,
    }


def print_emergency_pipeline(result):
    """
    Display the complete emergency response.
    """

    village = result["village"]
    facility = result["facility"]
    route = result["route"]
    alert = result["alert"]
    guidance = result["guidance"]

    print()
    print("=" * 70)
    print("AI-GIS EMERGENCY RESPONSE SYSTEM")
    print("=" * 70)

    # ---------------------------------------------------------
    # LOCATION
    # ---------------------------------------------------------

    print()
    print("📍 LOCATION")

    print(
        f"Village: "
        f"{village.get('village') or village.get('name')}"
    )

    print(
        f"District: "
        f"{village.get('district')}"
    )

    print(
        f"Vulnerability: "
        f"{village.get('vulnerability_score')}"
    )

    print(
        f"Welfare Priority: "
        f"{village.get('welfare_priority')}"
    )

    print(
        f"Flood Exposure: "
        f"{village.get('flood_exposure_pct')}%"
    )

    print(
        f"Service Gap: "
        f"{village.get('service_gap_score')}"
    )

    # ---------------------------------------------------------
    # ALERT
    # ---------------------------------------------------------

    print()
    print("🚨 CURRENT ALERT")

    print(
        f"Alert Level: "
        f"{alert['alert_level']}"
    )

    print("Reason:")

    for reason in alert["reasons"]:
        print(f"- {reason}")

    # ---------------------------------------------------------
    # FACILITY
    # ---------------------------------------------------------

    print()
    print("🏥 RECOMMENDED EMERGENCY FACILITY")

    print(
        f"Name: "
        f"{facility.get('facility_name') or facility.get('name')}"
    )

    print(
        f"Type: "
        f"{facility.get('facility_type') or facility.get('type')}"
    )

    print(
        f"Category: "
        f"{facility.get('category')}"
    )

    # ---------------------------------------------------------
    # ROUTE
    # ---------------------------------------------------------

    print()
    print("🛣️ FLOOD-AWARE ROUTE")

    print(
        f"Distance: "
        f"{route.get('route_distance_km') or route.get('distance_km')} km"
    )

    print(
        f"Estimated Time: "
        f"{route.get('estimated_time_minutes')} minutes"
    )

    print(
        f"Route Risk: "
        f"{route.get('route_risk')}"
    )

    print(
        f"Flood Exposure: "
        f"{route.get('flood_exposure_km')} km"
    )

    print(
        f"River Exposure: "
        f"{route.get('river_exposure_km')} km"
    )

    print(
        f"Flood High-Risk Segments: "
        f"{route.get('flood_high_risk_segments', 0)}"
    )

    print(
        f"River High-Risk Segments: "
        f"{route.get('river_high_risk_segments', 0)}"
    )

    # ---------------------------------------------------------
    # GUIDANCE
    # ---------------------------------------------------------

    print()
    print("📢 CITIZEN GUIDANCE")

    for index, message in enumerate(
        guidance["guidance"],
        start=1
    ):
        print(
            f"{index}. {message}"
        )

    # ---------------------------------------------------------
    # SAFETY
    # ---------------------------------------------------------

    print()
    print("⚠️ SAFETY STATUS")

    print(
        "Official Safety Clearance: NO"
    )

    print(
        "This system provides GIS-based "
        "decision support only."
    )

    print(
        "Follow official emergency instructions "
        "and evacuation orders."
    )

    print("=" * 70)


# -------------------------------------------------------------
# TEST
# -------------------------------------------------------------

if __name__ == "__main__":

    result = run_emergency_pipeline(
        village_name="Chikhalgaon",
        district="Chandrapur",
        facility_name="Rural Hospital, Sindewahi",
        official_alert=False,
        road_blocked=False,
    )

    print_emergency_pipeline(
        result
    )