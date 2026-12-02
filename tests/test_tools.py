
import asyncio

from services.grid_service import (
    get_grid_summary,
    get_feeder_status,
    get_active_alarms,
    normalize_feeder_id,
    analyze_fault_report
)

from services.tool_dispatcher import dispatch_tool


def test_grid_summary():

    result = get_grid_summary()

    assert result["success"] is True

    assert result["total_feeders"] == 8

    assert result["total_substations"] == 5


def test_valid_feeder():

    result = get_feeder_status("F3")

    assert result["success"] is True

    assert result["feeder"]["id"] == "F3"


def test_feeder_normalization():

    assert normalize_feeder_id(
        "Feeder 3"
    ) == "F3"

    assert normalize_feeder_id(
        "f-3"
    ) == "F3"

    assert normalize_feeder_id(
        "3"
    ) == "F3"


def test_invalid_feeder():

    result = get_feeder_status("F99")

    assert result["success"] is False

    assert result["error"] == "FEEDER_NOT_FOUND"


def test_active_alarms():

    result = get_active_alarms()

    assert result["success"] is True

    assert result["alarm_count"] == 1


def test_empty_fault_report():

    result = analyze_fault_report("")

    assert result["success"] is False

    assert result["error"] == "INVALID_REPORT"


def test_allowed_tool():

    result = asyncio.run(

        dispatch_tool(
            "get_grid_summary",
            {}
        )
    )

    assert result["success"] is True


def test_unauthorized_tool():

    result = asyncio.run(

        dispatch_tool(

            "shutdown_feeder",

            {
                "feeder_id": "F3"
            }
        )
    )

    assert result["success"] is False

    assert result["error"] == "TOOL_NOT_ALLOWED"


def test_missing_arguments():

    result = asyncio.run(

        dispatch_tool(
            "get_feeder_status",
            {}
        )
    )

    assert result["success"] is False

    assert result["error"] == "INVALID_ARGUMENTS"


def test_unexpected_arguments():

    result = asyncio.run(

        dispatch_tool(

            "get_grid_summary",

            {
                "unexpected": "value"
            }
        )
    )

    assert result["success"] is False

    assert result["error"] == "INVALID_ARGUMENTS"


def test_invalid_argument_type():

    result = asyncio.run(

        dispatch_tool(

            "get_feeder_status",

            {
                "feeder_id": 3
            }
        )
    )

    assert result["success"] is False

    assert result["error"] == "INVALID_ARGUMENT_TYPE"


def test_classification_with_mock(monkeypatch):

    def fake_analyze(report):

        return {

            "section": "Substation B / Feeder 3",

            "confidence": "High match",

            "source": "Mock classification"
        }

    monkeypatch.setattr(

        "services.grid_service.analyze",

        fake_analyze
    )

    result = asyncio.run(

        dispatch_tool(

            "analyze_fault_report",

            {
                "report": "Feeder 3 tripped"
            }
        )
    )

    assert result["success"] is True

    assert result["engineer_review_required"] is True

    assert result["section"] == (
        "Substation B / Feeder 3"
    )
