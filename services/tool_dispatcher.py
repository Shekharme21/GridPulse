
import asyncio
import time

from services.grid_service import (

    get_grid_summary,

    get_feeder_status,

    get_active_alarms,

    analyze_fault_report
)

from services.sop_service import (

    search_sop,

    get_sop_details,

    list_available_sops
)


TOOL_MAP = {

    "get_grid_summary":
        get_grid_summary,

    "get_feeder_status":
        get_feeder_status,

    "get_active_alarms":
        get_active_alarms,

    "analyze_fault_report":
        analyze_fault_report,

    "search_sop":
        search_sop,

    "get_sop_details":
        get_sop_details,

    "list_available_sops":
        list_available_sops
}


TOOL_PARAMETERS = {

    "get_grid_summary": set(),

    "get_feeder_status": {
        "feeder_id"
    },

    "get_active_alarms": set(),

    "analyze_fault_report": {
        "report"
    },

    "search_sop": {
        "query"
    },

    "get_sop_details": {
        "sop_id"
    },

    "list_available_sops": set()
}


async def dispatch_tool(name, args=None):

    started_at = time.perf_counter()

    if args is None:

        args = {}


    if (

        not isinstance(name, str)

        or name not in TOOL_MAP
    ):

        return {

            "success": False,

            "error": "TOOL_NOT_ALLOWED",

            "message": (
                "The requested action is not "
                "an approved GridPulse tool."
            )
        }


    if not isinstance(args, dict):

        return {

            "success": False,

            "error": "INVALID_ARGUMENTS"
        }


    required_parameters = TOOL_PARAMETERS[name]

    received_parameters = set(args.keys())


    if received_parameters != required_parameters:

        return {

            "success": False,

            "error": "INVALID_ARGUMENTS",

            "required_parameters":
                sorted(required_parameters)
        }


    if any(

        not isinstance(value, str)

        for value in args.values()
    ):

        return {

            "success": False,

            "error": "INVALID_ARGUMENT_TYPE"
        }


    try:

        result = await asyncio.wait_for(

            asyncio.to_thread(

                TOOL_MAP[name],

                **args
            ),

            timeout=20
        )


        if not isinstance(result, dict):

            raise TypeError(
                "Tool result must be a dictionary."
            )


        elapsed = round(

            (
                time.perf_counter()

                - started_at
            ) * 1000
        )


        print(

            f"TOOL EXECUTED: {name} | "

            f"{elapsed} ms | "

            f"Success: {result.get('success')}"
        )


        return {

            **result,

            "tool_name": name,

            "execution_ms": elapsed
        }


    except TimeoutError:

        return {

            "success": False,

            "error": "TOOL_TIMEOUT",

            "tool_name": name
        }


    except Exception as error:

        print(

            "TOOL ERROR:",

            name,

            type(error).__name__
        )


        return {

            "success": False,

            "error": "TOOL_EXECUTION_FAILED",

            "tool_name": name
        }
