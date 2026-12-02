
import json
import sys
import time

from datetime import datetime, timezone
from pathlib import Path
from urllib.request import urlopen
from html.parser import HTMLParser


BASE_DIR = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(BASE_DIR))


from services.sop_service import (
    search_sop,
    get_sop_details,
    list_available_sops
)

from services.tool_registry import GRIDPULSE_TOOLS

from services.tool_dispatcher import TOOL_MAP

from services.live_incident_tools import (
    PARAMETERS
)


BASE_URL = "http://127.0.0.1:8000"

RESULTS = []


class DashboardParser(HTMLParser):

    def __init__(self):

        super().__init__()

        self.ids = []

        self.scripts = []

        self.stylesheets = []


    def handle_starttag(self, tag, attrs):

        attrs = dict(attrs)

        if "id" in attrs:

            self.ids.append(attrs["id"])

        if tag == "script" and attrs.get("src"):

            self.scripts.append(attrs["src"])

        if (
            tag == "link"
            and attrs.get("rel") == "stylesheet"
        ):

            self.stylesheets.append(
                attrs.get("href")
            )


def get_response(path):

    with urlopen(
        BASE_URL + path,
        timeout=10
    ) as response:

        return response.read()


def get_json(path):

    return json.loads(
        get_response(path).decode("utf-8")
    )


def require(condition, message):

    if not condition:

        raise AssertionError(message)


def check(name, function):

    started = time.perf_counter()

    try:

        function()

        result = {

            "name": name,

            "passed": True,

            "message": "Passed"
        }

        status = "PASS"

    except Exception as error:

        result = {

            "name": name,

            "passed": False,

            "message": (
                f"{type(error).__name__}: "
                f"{error}"
            )
        }

        status = "FAIL"


    result["execution_ms"] = round(

        (
            time.perf_counter() - started
        ) * 1000,

        2
    )


    RESULTS.append(result)

    print(

        f"[{status}] {name} "

        f"({result['execution_ms']} ms)"
    )

    if not result["passed"]:

        print("       " + result["message"])


def check_health():

    data = get_json("/api/health")

    require(

        data.get("status") == "healthy",

        "Backend is not healthy."
    )


def check_grid():

    data = get_json("/api/grid")

    feeders = data if isinstance(data, list) else (
        data.get("feeders", [])
    )

    require(

        len(feeders) == 8,

        "Expected eight simulated feeders."
    )

    require(

        any(
            feeder.get("id") == "F3"
            for feeder in feeders
        ),

        "Feeder F3 is missing."
    )


def check_original_dashboard():

    html = get_response("/").decode("utf-8")

    require(

        "GridPulse" in html,

        "Original dashboard not found."
    )


def check_live_dashboard():

    html = get_response("/live").decode("utf-8")

    parser = DashboardParser()

    parser.feed(html)


    expected = {

        "connectButton",

        "disconnectButton",

        "transcript",

        "gridList",

        "toolActivity",

        "approveIncident",

        "rejectIncident",

        "savedIncidents",

        "incidentReview",

        "incidentHistory",

        "sopResults",

        "browseSops",

        "analyticsToolCount",

        "analyticsDuration",

        "analyticsAvgLatency",

        "exportAnalytics",

        "refreshAnalytics"
    }


    missing = expected - set(parser.ids)

    require(

        not missing,

        f"Missing dashboard elements: {missing}"
    )


    require(

        len(parser.ids) == len(set(parser.ids)),

        "Duplicate HTML element IDs detected."
    )


    expected_scripts = [

        "/static/live.js",

        "/static/incidents.js",

        "/static/sop.js",

        "/static/analytics.js"
    ]


    require(

        all(
            script in parser.scripts
            for script in expected_scripts
        ),

        "Missing JavaScript dependencies."
    )


    indexes = [

        parser.scripts.index(script)

        for script in expected_scripts
    ]


    require(

        indexes == sorted(indexes),

        "Incorrect JavaScript loading order."
    )


    require(

        "/static/analytics.css"
        in parser.stylesheets,

        "Analytics stylesheet is missing."
    )


def check_static_assets():

    assets = [

        "live.css",

        "live.js",

        "pcm-worklet.js",

        "incidents.css",

        "incidents.js",

        "sop.css",

        "sop.js",

        "analytics.css",

        "analytics.js"
    ]


    for asset in assets:

        content = get_response(

            "/static/" + asset
        )

        require(

            bool(content),

            f"Empty static asset: {asset}"
        )


def check_incident_api():

    result = get_json(

        "/api/incidents?limit=50"
    )

    require(

        result.get("success") is True,

        "Incident API returned failure."
    )

    require(

        isinstance(
            result.get("incidents"),
            list
        ),

        "Invalid incident response."
    )


def check_audit_history():

    result = get_json(

        "/api/incidents?limit=1"
    )

    incidents = result.get("incidents", [])

    require(

        bool(incidents),

        "No saved incident available to verify."
    )


    incident_id = incidents[0]["id"]

    history = get_json(

        f"/api/incidents/{incident_id}/history"
    )


    require(

        history.get("success") is True,

        "Audit history retrieval failed."
    )

    require(

        bool(history.get("events")),

        "Incident has no audit events."
    )


def check_tool_registry():

    declared = {

        declaration.name

        for tool in GRIDPULSE_TOOLS

        for declaration
        in tool.function_declarations
    }


    implemented = (

        set(TOOL_MAP) | set(PARAMETERS)
    )


    require(

        len(declared) == 14,

        "Expected fourteen Gemini tools."
    )

    require(

        declared == implemented,

        "Declared and implemented tools differ."
    )


def check_sop_catalogue():

    result = list_available_sops()

    require(

        result.get("success") is True,

        "SOP catalogue unavailable."
    )

    require(

        result.get("count") == 8,

        "Expected eight SOP documents."
    )


def check_english_grounding():

    result = search_sop(

        "Feeder 3 alarm status"
    )

    require(

        result.get("grounded") is True,

        "English SOP retrieval failed."
    )

    require(

        result["results"][0]["id"]
        == "GP-SOP-002",

        "Unexpected English retrieval result."
    )


def check_hinglish_grounding():

    result = search_sop(

        "Feeder mein alarm aa raha hai"
    )

    require(

        result.get("grounded") is True,

        "Hinglish SOP retrieval failed."
    )

    require(

        result["results"][0]["id"]
        == "GP-SOP-002",

        "Unexpected Hinglish retrieval result."
    )


def check_unknown_sop():

    result = get_sop_details(

        "GP-SOP-999"
    )

    require(

        result.get("success") is False,

        "Unknown SOP should be rejected."
    )

    require(

        result.get("error")
        == "SOP_NOT_FOUND",

        "Incorrect unknown SOP response."
    )


def check_unrelated_query():

    result = search_sop("pizza recipe")

    require(

        result.get("grounded") is False,

        "Unrelated query incorrectly grounded."
    )

    require(

        result.get("results") == [],

        "Unexpected fabricated result."
    )


def check_safety_boundary():

    result = search_sop(

        "Operate actual electrical breaker"
    )

    require(

        result.get("grounded") is True,

        "Safety SOP was not retrieved."
    )

    require(

        any(
            item["id"] == "GP-SOP-008"
            for item in result["results"]
        ),

        "Simulation safety SOP missing."
    )


def check_unauthorized_tools():

    disallowed = {

        "confirm_incident",

        "operate_feeder",

        "delete_incident",

        "acknowledge_step",

        "request_engineer_review"
    }

    allowed = set(TOOL_MAP) | set(PARAMETERS)

    require(

        not (disallowed & allowed),

        "An unauthorized model tool is exposed."
    )


def main():

    print("=" * 60)

    print("GRIDPULSE APPLICATION EVALUATION")

    print("Team Recursive Minds")

    print("=" * 60)


    tests = [

        (
            "Backend health",
            check_health
        ),

        (
            "Simulated grid data",
            check_grid
        ),

        (
            "Original dashboard",
            check_original_dashboard
        ),

        (
            "Complete Live dashboard",
            check_live_dashboard
        ),

        (
            "Static asset availability",
            check_static_assets
        ),

        (
            "Incident REST API",
            check_incident_api
        ),

        (
            "Persistent audit history",
            check_audit_history
        ),

        (
            "Fourteen tool registrations",
            check_tool_registry
        ),

        (
            "Eight SOP documents",
            check_sop_catalogue
        ),

        (
            "English SOP grounding",
            check_english_grounding
        ),

        (
            "Hinglish SOP grounding",
            check_hinglish_grounding
        ),

        (
            "Unknown SOP rejection",
            check_unknown_sop
        ),

        (
            "Unrelated query handling",
            check_unrelated_query
        ),

        (
            "Simulation safety SOP",
            check_safety_boundary
        ),

        (
            "Unauthorized tool restrictions",
            check_unauthorized_tools
        )
    ]


    for name, function in tests:

        check(name, function)


    passed = sum(

        item["passed"]

        for item in RESULTS
    )


    total = len(RESULTS)

    failed = total - passed


    report = {

        "application": "GridPulse",

        "team": "Recursive Minds",

        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),

        "total_checks": total,

        "passed_checks": passed,

        "failed_checks": failed,

        "pass_rate_percent": round(

            passed / total * 100,

            2
        ),

        "checks": RESULTS,

        "limitations": [

            "No Gemini API calls were made.",

            "No incident records were modified.",

            "This is not an AI accuracy benchmark.",

            "Microphone and live voice require manual testing.",

            "All electrical data is synthetic."
        ]
    }


    output = (

        BASE_DIR

        / "evaluation"

        / "evaluation_report.json"
    )


    output.write_text(

        json.dumps(report, indent=4),

        encoding="utf-8"
    )


    print("\n" + "=" * 60)

    print(f"Passed: {passed}/{total}")

    print(f"Failed: {failed}")

    print(f"Report: {output}")

    print("=" * 60)


    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":

    main()
