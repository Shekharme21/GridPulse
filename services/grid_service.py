
from collections import Counter
from copy import deepcopy

from server import GRID, analyze


def get_grid_summary():

    feeders = deepcopy(GRID)

    stations = sorted({
        feeder["station"]
        for feeder in feeders
    })

    status_counts = Counter(
        str(feeder["status"]).lower()
        for feeder in feeders
    )

    return {

        "success": True,

        "environment": "simulation",

        "total_substations": len(stations),

        "total_feeders": len(feeders),

        "substations": stations,

        "status_counts": dict(status_counts),

        "active_alarm_count": status_counts.get(
            "alarm", 0
        ),

        "message": (
            "All readings are synthetic. "
            "No real equipment is connected."
        )
    }


def normalize_feeder_id(feeder_id):

    if not isinstance(feeder_id, str):
        return ""

    value = feeder_id.strip().upper()

    value = value.replace("FEEDER", "")

    value = value.replace(" ", "")

    value = value.replace("-", "")

    if value.isdigit():

        value = "F" + value

    return value


def get_feeder_status(feeder_id):

    normalized_id = normalize_feeder_id(
        feeder_id
    )

    for feeder in GRID:

        if feeder["id"].upper() == normalized_id:

            return {

                "success": True,

                "environment": "simulation",

                "feeder": deepcopy(feeder),

                "message": (
                    "Synthetic training data only."
                )
            }

    return {

        "success": False,

        "error": "FEEDER_NOT_FOUND",

        "message": (
            "The requested feeder does not exist "
            "in the simulated grid."
        ),

        "available_feeders": [
            feeder["id"]
            for feeder in GRID
        ]
    }


def get_active_alarms():

    alarms = [

        deepcopy(feeder)

        for feeder in GRID

        if str(
            feeder["status"]
        ).lower() == "alarm"
    ]

    return {

        "success": True,

        "environment": "simulation",

        "alarm_count": len(alarms),

        "alarms": alarms
    }


def analyze_fault_report(report):

    if not isinstance(report, str):

        return {
            "success": False,
            "error": "INVALID_REPORT"
        }

    report = report.strip()

    if not report or len(report) > 2000:

        return {

            "success": False,

            "error": "INVALID_REPORT",

            "message": (
                "Report must contain between "
                "1 and 2000 characters."
            )
        }

    result = analyze(report)

    if not isinstance(result, dict):

        return {

            "success": False,

            "error": "INVALID_CLASSIFICATION"
        }

    return {

        "success": True,

        "environment": "simulation",

        "report": report,

        "section": result.get("section"),

        "confidence": result.get("confidence"),

        "source": result.get("source"),

        "engineer_review_required": True,

        "message": (
            "This is a simulated classification, "
            "not a verified diagnosis. "
            "Confidence is not a calibrated probability."
        )
    }
