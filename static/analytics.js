
/* GridPulse Session Intelligence */

const analyticsElement = (id) =>
    document.getElementById(id);


function createAnalyticsState() {

    return {

        startedAt: null,

        endedAt: null,

        model: null,

        connectionMs: null,

        totalTools: 0,

        successfulTools: 0,

        failedTools: 0,

        totalLatency: 0,

        latencySamples: 0,

        sopRequests: 0,

        sopDocuments: 0,

        sopReferences: new Set(),

        approvedDecisions: 0,

        rejectedDecisions: 0,

        failedDecisions: 0,

        interruptions: 0,

        categories: {

            grid: 0,

            incident: 0,

            sop: 0,

            other: 0
        },

        tools: {}
    };
}


let sessionAnalytics = createAnalyticsState();

let analyticsRefreshVersion = 0;


let persistentIncidentStats = {

    available: false,

    count: 0,

    underReview: 0,

    acknowledged: 0,

    engineerReview: 0,

    other: 0
};


const analyticsGridTools = new Set([

    "get_grid_summary",

    "get_feeder_status",

    "get_active_alarms",

    "analyze_fault_report"
]);


const analyticsSopTools = new Set([

    "search_sop",

    "get_sop_details",

    "list_available_sops"
]);


const analyticsIncidentTools = new Set([

    "propose_incident",

    "list_recent_incidents",

    "get_incident_status",

    "get_current_review_step",

    "propose_step_acknowledgment",

    "propose_engineer_review",

    "get_incident_history"
]);


// ======================================
// DISPLAY UTILITIES
// ======================================

function setAnalyticsText(id, value) {

    const element = analyticsElement(id);

    if (element) {

        element.textContent = value;
    }
}


function setAnalyticsBar(id, value, total) {

    const element = analyticsElement(id);

    if (!element) return;

    const percentage = total > 0

        ? Math.min(100, value / total * 100)

        : 0;

    element.style.width = `${percentage}%`;
}


function getSessionDuration() {

    if (!sessionAnalytics.startedAt) {

        return 0;
    }

    const end = sessionAnalytics.endedAt

        || Date.now();

    return Math.max(

        0,

        Math.floor(

            (end - sessionAnalytics.startedAt)

            / 1000
        )
    );
}


function formatSessionDuration(seconds) {

    const hours = Math.floor(seconds / 3600);

    const minutes = Math.floor(

        seconds % 3600 / 60
    );

    const remainingSeconds = seconds % 60;

    return [

        hours,

        minutes,

        remainingSeconds

    ].map(

        value => String(value).padStart(2, "0")

    ).join(":");
}


function updateSessionClock() {

    setAnalyticsText(

        "analyticsDuration",

        formatSessionDuration(

            getSessionDuration()
        )
    );
}


function renderAnalytics() {

    const data = sessionAnalytics;


    const successRate = data.totalTools

        ? (

            data.successfulTools

            / data.totalTools

            * 100

        ).toFixed(1) + "%"

        : "—";


    const averageLatency = data.latencySamples

        ? Math.round(

            data.totalLatency

            / data.latencySamples

        ) + " ms"

        : "—";


    setAnalyticsText(

        "analyticsToolCount",

        data.totalTools
    );


    setAnalyticsText(

        "analyticsSuccessful",

        data.successfulTools
    );


    setAnalyticsText(

        "analyticsFailed",

        data.failedTools
    );


    setAnalyticsText(

        "analyticsSuccessRate",

        successRate
    );


    setAnalyticsText(

        "analyticsAvgLatency",

        averageLatency
    );


    setAnalyticsText(

        "analyticsSopRequests",

        data.sopRequests
    );


    setAnalyticsText(

        "analyticsSopDocuments",

        data.sopDocuments
    );


    setAnalyticsText(

        "analyticsUniqueSops",

        data.sopReferences.size
    );


    setAnalyticsText(

        "analyticsApproved",

        data.approvedDecisions
    );


    setAnalyticsText(

        "analyticsRejected",

        data.rejectedDecisions
    );


    setAnalyticsText(

        "analyticsFailedDecisions",

        data.failedDecisions
    );


    setAnalyticsText(

        "analyticsInterruptions",

        data.interruptions
    );


    for (const category of [

        "grid",

        "incident",

        "sop",

        "other"
    ]) {

        setAnalyticsText(

            `analyticsCategory-${category}`,

            data.categories[category]
        );


        setAnalyticsBar(

            `analyticsBar-${category}`,

            data.categories[category],

            data.totalTools
        );
    }


    updateSessionClock();

    renderToolPerformance();
}


// ======================================
// INDIVIDUAL TOOL PERFORMANCE
// ======================================

function renderToolPerformance() {

    const container = analyticsElement(

        "analyticsToolPerformance"
    );

    if (!container) return;

    container.replaceChildren();


    const entries = Object.entries(

        sessionAnalytics.tools
    );


    if (!entries.length) {

        container.textContent =

            "No tool results recorded yet.";

        return;
    }


    entries.sort(

        (a, b) => b[1].calls - a[1].calls
    );


    for (const [name, data] of entries) {

        const row = document.createElement("div");

        row.className = "analytics-tool-row";


        const title = document.createElement("strong");

        title.textContent = name;


        const calls = document.createElement("span");

        calls.textContent = `${data.calls} calls`;


        const success = document.createElement("span");

        success.textContent =

            `${data.success} successful`;


        const latency = document.createElement("span");

        latency.textContent = data.samples

            ? Math.round(

                data.latency / data.samples

            ) + " ms avg"

            : "—";


        row.append(

            title,

            calls,

            success,

            latency
        );


        container.appendChild(row);
    }
}


// ======================================
// ACTUAL BACKEND TOOL METRICS
// ======================================

function recordToolResult(message) {

    if (!sessionAnalytics.startedAt) {

        return;
    }

    const result = message.result || {};

    const name = message.name || "unknown_tool";

    const data = sessionAnalytics;


    data.totalTools++;


    if (result.success === true) {

        data.successfulTools++;

    } else {

        data.failedTools++;
    }


    let category = "other";


    if (analyticsGridTools.has(name)) {

        category = "grid";

    } else if (analyticsIncidentTools.has(name)) {

        category = "incident";

    } else if (analyticsSopTools.has(name)) {

        category = "sop";
    }


    data.categories[category]++;


    if (!Object.hasOwn(data.tools, name)) {

        Object.defineProperty(data.tools, name, {

            value: {

                calls: 0,

                success: 0,

                failed: 0,

                latency: 0,

                samples: 0
            },

            enumerable: true
        });
    }


    const tool = data.tools[name];

    tool.calls++;


    if (result.success === true) {

        tool.success++;

    } else {

        tool.failed++;
    }


    const latency = result.execution_ms;


    if (

        typeof latency === "number"

        && Number.isFinite(latency)

        && latency >= 0
    ) {

        data.totalLatency += latency;

        data.latencySamples++;

        tool.latency += latency;

        tool.samples++;
    }


    if (category === "sop") {

        recordSopAnalytics(name, result);
    }


    renderAnalytics();
}


// ======================================
// SOP RETRIEVAL ANALYTICS
// ======================================

function recordSopAnalytics(name, result) {

    sessionAnalytics.sopRequests++;


    if (result.success !== true) {

        return;
    }


    let documents = [];


    if (

        name === "search_sop"

        && result.grounded === true
    ) {

        documents = result.results || [];

    } else if (

        name === "get_sop_details"

        && result.sop
    ) {

        documents = [result.sop];
    }


    // Catalogue listings are not counted
    // as full document retrievals.

    sessionAnalytics.sopDocuments +=

        documents.length;


    for (const item of documents) {

        sessionAnalytics.sopReferences.add(

            `${item.id} v${item.version}`
        );
    }
}


// ======================================
// PERSISTENT INCIDENT STATISTICS
// ======================================

async function refreshIncidentAnalytics() {

    const version = ++analyticsRefreshVersion;


    try {

        const response = await fetch(

            "/api/incidents?limit=50",

            { cache: "no-store" }
        );


        const result = await response.json();


        if (

            !response.ok

            || result.success !== true

            || !Array.isArray(result.incidents)
        ) {

            throw new Error(

                "Incident statistics unavailable."
            );
        }


        if (version !== analyticsRefreshVersion) {

            return;
        }


        const incidents = result.incidents;


        const stats = {

            available: true,

            count: incidents.length,

            underReview: 0,

            acknowledged: 0,

            engineerReview: 0,

            other: 0
        };


        for (const incident of incidents) {

            switch (incident.status) {

                case "UNDER_REVIEW":

                    stats.underReview++;

                    break;


                case "REVIEW_ACKNOWLEDGED":

                    stats.acknowledged++;

                    break;


                case "ENGINEER_REVIEW_REQUIRED":

                    stats.engineerReview++;

                    break;


                default:

                    stats.other++;
            }
        }


        persistentIncidentStats = stats;

        renderIncidentAnalytics();

    } catch (error) {

        if (version !== analyticsRefreshVersion) {

            return;
        }


        persistentIncidentStats = {

            available: false,

            count: 0,

            underReview: 0,

            acknowledged: 0,

            engineerReview: 0,

            other: 0
        };

        renderIncidentAnalytics();
    }
}


function renderIncidentAnalytics() {

    const data = persistentIncidentStats;


    setAnalyticsText(

        "analyticsIncidentStatus",

        data.available

            ? "Latest 50 saved incidents"

            : "Incident statistics unavailable"
    );


    const statuses = [

        ["Total", data.count],

        ["UnderReview", data.underReview],

        ["Acknowledged", data.acknowledged],

        ["EngineerReview", data.engineerReview],

        ["Other", data.other]
    ];


    for (const [label, value] of statuses) {

        setAnalyticsText(

            `analyticsIncidents${label}`,

            data.available ? value : "—"
        );


        setAnalyticsBar(

            `analyticsIncidentBar${label}`,

            data.available ? value : 0,

            data.count
        );
    }
}


// ======================================
// LIVE WEBSOCKET EVENT INTEGRATION
// ======================================

function handleAnalyticsEvent(message) {

    switch (message.type) {


        case "connected":

            sessionAnalytics = createAnalyticsState();

            sessionAnalytics.startedAt = Date.now();

            sessionAnalytics.model = message.model;

            sessionAnalytics.connectionMs =

                message.connection_ms ?? null;

            renderAnalytics();

            refreshIncidentAnalytics();

            break;


        case "tool_result":

            recordToolResult(message);

            break;


        case "interrupted":

            sessionAnalytics.interruptions++;

            renderAnalytics();

            break;


        case "incident_decision_result":

            const result = message.result || {};


            if (result.success !== true) {

                sessionAnalytics.failedDecisions++;

            } else if (result.rejected === true) {

                sessionAnalytics.rejectedDecisions++;

            } else {

                sessionAnalytics.approvedDecisions++;
            }


            renderAnalytics();

            refreshIncidentAnalytics();

            break;
    }
}


function endAnalyticsSession() {

    if (

        sessionAnalytics.startedAt

        && !sessionAnalytics.endedAt
    ) {

        sessionAnalytics.endedAt = Date.now();
    }

    renderAnalytics();

    refreshIncidentAnalytics();
}


// ======================================
// SESSION REPORT EXPORT
// ======================================

async function exportAnalyticsReport() {

    await refreshIncidentAnalytics();

    const data = sessionAnalytics;


    const report = {

        application: "GridPulse",

        team: "Recursive Minds",

        environment: "simulation",

        generated_at: new Date().toISOString(),

        model: data.model,

        session_started_at: data.startedAt

            ? new Date(data.startedAt).toISOString()

            : null,

        session_ended_at: data.endedAt

            ? new Date(data.endedAt).toISOString()

            : null,

        session_duration_seconds:

            getSessionDuration(),

        connection_ms: data.connectionMs,

        tool_results: data.totalTools,

        successful_tools: data.successfulTools,

        failed_tools: data.failedTools,

        tool_success_rate_percent: data.totalTools

            ? Number((

                data.successfulTools

                / data.totalTools

                * 100

            ).toFixed(2))

            : null,

        average_tool_execution_ms:

            data.latencySamples

                ? Math.round(

                    data.totalLatency

                    / data.latencySamples
                )

                : null,

        sop_tool_requests: data.sopRequests,

        sop_documents_retrieved: data.sopDocuments,

        unique_sop_references: [

            ...data.sopReferences
        ],

        voice_proposal_decisions: {

            approved: data.approvedDecisions,

            rejected: data.rejectedDecisions,

            failed: data.failedDecisions
        },

        interruptions: data.interruptions,

        tool_categories: data.categories,

        tool_performance: data.tools,

        incident_statistics_scope:

            "Latest 50 saved incidents",

        incident_statistics: persistentIncidentStats,

        limitations: [

            "Session analytics are browser-local.",

            "SOP retrieval uses keyword matching.",

            "Tool success does not establish AI answer accuracy.",

            "No actual electrical equipment is controlled.",

            "No actual engineer is notified."
        ]
    };


    const blob = new Blob(

        [JSON.stringify(report, null, 2)],

        { type: "application/json" }
    );


    const url = URL.createObjectURL(blob);


    const link = document.createElement("a");

    link.href = url;

    link.download =

        "GridPulse-Session-Report.json";


    link.click();

    URL.revokeObjectURL(url);
}


// ======================================
// INITIALIZATION
// ======================================

analyticsElement("refreshAnalytics")

    .addEventListener(

        "click",

        refreshIncidentAnalytics
    );


analyticsElement("exportAnalytics")

    .addEventListener(

        "click",

        exportAnalyticsReport
    );


setInterval(updateSessionClock, 1000);


renderAnalytics();

refreshIncidentAnalytics();
