
from google.genai import types


def declaration(name, description, **properties):

    parameters = {

        "type": "OBJECT",

        "properties": {

            key: {

                "type": "STRING",

                "description": value
            }

            for key, value in properties.items()
        }
    }

    if properties:

        parameters["required"] = list(properties)

    return types.FunctionDeclaration(

        name=name,

        description=description,

        parameters=parameters
    )


GRIDPULSE_TOOLS = [

    types.Tool(

        function_declarations=[

            declaration(
                "get_grid_summary",
                "Retrieve current synthetic grid "
                "summary and alarm counts."
            ),

            declaration(
                "get_feeder_status",
                "Retrieve a specific simulated feeder status.",
                feeder_id="Identifier such as F3"
            ),

            declaration(
                "get_active_alarms",
                "Retrieve all active synthetic alarms."
            ),

            declaration(
                "analyze_fault_report",
                "Classify a simulated report without "
                "creating an incident.",
                report="Original report"
            ),

            declaration(
                "propose_incident",
                "Prepare a classified incident proposal "
                "when asked to create or record an incident. "
                "Does not create it. Browser confirmation required.",
                report="Original operator report"
            ),

            declaration(
                "list_recent_incidents",
                "Retrieve up to ten saved simulated incidents."
            ),

            declaration(
                "get_incident_status",
                "Retrieve a saved simulated incident.",
                incident_id="Exact incident ID from backend"
            ),

            declaration(
                "get_current_review_step",
                "Retrieve current administrative review step.",
                incident_id="Exact incident ID from backend"
            ),

            declaration(
                "propose_step_acknowledgment",
                "Prepare a request to acknowledge the current "
                "administrative step. No change until browser "
                "confirmation.",
                incident_id="Exact incident ID from backend"
            ),

            declaration(
                "propose_engineer_review",
                "Prepare a human review request. No notification "
                "or change until browser confirmation.",
                incident_id="Exact incident ID from backend",
                reason="Operator reason"
            ),

            declaration(
                "get_incident_history",
                "Retrieve recent audit history for an incident.",
                incident_id="Exact incident ID from backend"
            ),

            declaration(
                "search_sop",
                "Search the fictional GridPulse training SOP "
                "knowledge base before providing procedural "
                "guidance. Cite only retrieved SOP identifiers "
                "and versions. If no match exists, do not invent "
                "procedure guidance.",
                query="Operator question or fault report"
            ),

            declaration(
                "get_sop_details",
                "Retrieve an exact fictional training SOP "
                "including version, guidance and safety boundaries.",
                sop_id="Exact SOP identifier such as GP-SOP-002"
            ),

            declaration(
                "list_available_sops",
                "Retrieve the complete catalogue of available "
                "GridPulse fictional training SOP documents."
            )

        ]
    )
]
