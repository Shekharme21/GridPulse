
let pendingIncidentAction = null;
let selectedIncident = null;
let incidentBusy = false;
let toolExecutionCount = 0;
let incidentRefreshVersion = 0;

const incidentElement = (id) =>
    document.getElementById(id);


function createElement(tag, text, className) {

    const element = document.createElement(tag);

    if (text !== undefined) {
        element.textContent = text;
    }

    if (className) {
        element.className = className;
    }

    return element;
}


function incidentMessage(text, error = false) {

    const element = incidentElement("incidentMessage");

    element.textContent = text;

    element.className = error
        ? "incident-error"
        : "incident-success";
}


async function incidentApi(path, options = {}) {

    const response = await fetch(path, options);

    const result = await response.json();

    if (!response.ok || result.success === false) {

        throw new Error(
            result.error || `HTTP ${response.status}`
        );
    }

    return result;
}


// ======================================
// AGENT ACTIVITY
// ======================================

function displayToolActivity(message) {

    const container = incidentElement("toolActivity");

    if (container.dataset.empty === "true") {

        container.replaceChildren();

        container.dataset.empty = "false";
    }

    const isResult = message.type === "tool_result";

    const result = message.result || {};

    const entry = createElement(
        "div",
        undefined,
        "tool-entry"
    );

    const heading = createElement(
        "strong",
        message.name || "Unknown tool"
    );

    const status = createElement(
        "span",
        isResult
            ? result.success
                ? "SUCCESS"
                : "REJECTED / FAILED"
            : "REQUESTED",
        isResult
            ? result.success
                ? "tool-success"
                : "tool-failed"
            : "tool-requested"
    );

    entry.append(heading, status);

    if (!isResult) {

        toolExecutionCount++;

        incidentElement("toolCount").textContent =
            toolExecutionCount;

    } else {

        const details = createElement("details");

        const summary = createElement(
            "summary",
            `View result · ${result.execution_ms ?? 0} ms`
        );

        // Avoid displaying browser-only decision IDs
        // in the general activity log.

        const visibleResult = { ...result };

        if (visibleResult.proposal) {

            visibleResult.proposal = {
                ...visibleResult.proposal
            };

            delete visibleResult.proposal.action_id;
        }

        const output = createElement(
            "pre",
            JSON.stringify(visibleResult, null, 2)
        );

        details.append(summary, output);

        entry.appendChild(details);
    }

    container.prepend(entry);

    while (container.children.length > 50) {

        container.lastElementChild.remove();
    }
}


// ======================================
// OPERATOR CONFIRMATION
// ======================================

function showIncidentProposal(proposal) {

    if (!proposal || !proposal.action_id) {
        return;
    }

    pendingIncidentAction = proposal;

    const container = incidentElement("proposalDetails");

    container.replaceChildren();

    const titles = {
        create: "Create Training Incident",
        acknowledge: "Acknowledge Review Step",
        escalate: "Request Engineer Review"
    };

    container.appendChild(
        createElement(
            "h3",
            titles[proposal.action] || "Pending Decision"
        )
    );


    if (proposal.action === "create") {

        container.appendChild(
            createElement("p", proposal.report)
        );

        const classification =
            proposal.classification || {};

        container.appendChild(
            createElement(
                "strong",
                classification.section || "Unclassified"
            )
        );

        container.appendChild(
            createElement(
                "p",
                `Confidence: ${
                    classification.confidence || "Unknown"
                }`
            )
        );

        container.appendChild(
            createElement(
                "p",
                `Source: ${
                    classification.source || "Unknown"
                }`,
                "muted"
            )
        );

    } else if (proposal.action === "acknowledge") {

        container.appendChild(
            createElement(
                "p",
                `Incident: ${proposal.incident_id}`
            )
        );

        container.appendChild(
            createElement(
                "strong",
                `Step ${proposal.expected_step + 1}: ${
                    proposal.step
                }`
            )
        );

    } else if (proposal.action === "escalate") {

        container.appendChild(
            createElement(
                "p",
                `Incident: ${proposal.incident_id}`
            )
        );

        container.appendChild(
            createElement("p", proposal.reason)
        );
    }

    container.appendChild(
        createElement(
            "p",
            "No action has been applied. Explicit operator confirmation is required.",
            "incident-warning"
        )
    );

    container.appendChild(
        createElement(
            "p",
            `Proposal validity: ${
                proposal.expires_in_seconds || 300
            } seconds.`,
            "muted"
        )
    );

    incidentElement("approveIncident").disabled = false;

    incidentElement("rejectIncident").disabled = false;

    incidentMessage("Awaiting operator decision.");
}


function clearIncidentProposal(
    text = "No pending operator decision."
) {

    pendingIncidentAction = null;

    incidentElement("proposalDetails").textContent = text;

    incidentElement("approveIncident").disabled = true;

    incidentElement("rejectIncident").disabled = true;
}


function submitIncidentDecision(approved) {

    if (!pendingIncidentAction) {
        return;
    }

    if (
        !socket ||
        socket.readyState !== WebSocket.OPEN
    ) {

        incidentMessage(
            "Connect Gemini Live before confirming.",
            true
        );

        return;
    }

    incidentElement("approveIncident").disabled = true;

    incidentElement("rejectIncident").disabled = true;

    socket.send(JSON.stringify({

        type: "incident_decision",

        action_id: pendingIncidentAction.action_id,

        approved: approved
    }));

    incidentMessage("Submitting operator decision...");
}


async function handleIncidentDecision(message) {

    if (
        !pendingIncidentAction ||
        pendingIncidentAction.action_id !== message.action_id
    ) {

        return;
    }

    const result = message.result || {};

    clearIncidentProposal();

    if (!result.success) {

        incidentMessage(
            result.error || "Decision failed.",
            true
        );

        await loadIncidents();

        return;
    }

    if (result.rejected) {

        incidentMessage(
            "Proposal rejected. No action applied."
        );

        addLog(
            "System",
            "Operator rejected the incident proposal."
        );

        return;
    }

    if (result.incident) {

        selectedIncident = result.incident.id;
    }

    incidentMessage(
        "Operator decision applied successfully."
    );

    addLog(
        "System",
        "Incident decision successfully recorded."
    );

    await loadIncidents();
}


// ======================================
// SAVED INCIDENTS
// ======================================

async function loadIncidents() {

    const refreshVersion = ++incidentRefreshVersion;

    try {

        const data = await incidentApi(
            "/api/incidents?limit=50"
        );

        if (refreshVersion !== incidentRefreshVersion) {
            return;
        }

        const incidents = data.incidents || [];

        incidentElement("incidentCount").textContent =
            data.count;

        const container =
            incidentElement("savedIncidents");

        container.replaceChildren();

        if (!incidents.length) {

            selectedIncident = null;

            container.textContent =
                "No saved incidents.";

            incidentElement("incidentReview")
                .textContent = "Select an incident.";

            incidentElement("incidentHistory")
                .textContent = "No audit history.";

            incidentElement("acknowledgeIncident")
                .disabled = true;

            incidentElement("escalateIncident")
                .disabled = true;

            return;
        }

        if (
            !incidents.some(
                item => item.id === selectedIncident
            )
        ) {

            selectedIncident = incidents[0].id;
        }

        for (const incident of incidents) {

            const button = createElement(
                "button",
                undefined,
                "saved-incident"
            );

            button.type = "button";

            if (incident.id === selectedIncident) {

                button.classList.add("selected");
            }

            button.append(

                createElement(
                    "strong",
                    incident.section
                ),

                createElement(
                    "small",
                    incident.id
                ),

                createElement(
                    "span",
                    incident.status.replaceAll("_", " "),
                    "incident-status"
                ),

                createElement(
                    "small",
                    `Review: ${incident.current_step}/${
                        incident.steps.length
                    }`
                )
            );

            button.addEventListener("click", () => {

                selectedIncident = incident.id;

                loadIncidents();
            });

            container.appendChild(button);
        }

        await loadIncidentDetails(
            selectedIncident,
            refreshVersion
        );

    } catch (error) {

        if (refreshVersion === incidentRefreshVersion) {

            incidentMessage(error.message, true);
        }
    }
}


// ======================================
// REVIEW AND AUDIT HISTORY
// ======================================

async function loadIncidentDetails(
    incidentId,
    refreshVersion
) {

    if (!incidentId) {
        return;
    }

    const path =
        `/api/incidents/${encodeURIComponent(incidentId)}`;

    const [data, history] = await Promise.all([

        incidentApi(path),

        incidentApi(`${path}/history`)
    ]);

    if (
        refreshVersion !== incidentRefreshVersion ||
        selectedIncident !== incidentId
    ) {

        return;
    }

    const incident = data.incident;

    const container =
        incidentElement("incidentReview");

    container.replaceChildren();

    container.append(

        createElement("h3", incident.section),

        createElement("p", incident.report),

        createElement(
            "p",
            `Status: ${incident.status}`,
            "incident-status"
        ),

        createElement(
            "p",
            `Review progress: ${incident.current_step}/${
                incident.steps.length
            }`
        )
    );

    const progress = document.createElement("progress");

    progress.max = incident.steps.length;

    progress.value = incident.current_step;

    progress.setAttribute(
        "aria-label",
        "Administrative review progress"
    );

    container.appendChild(progress);

    incident.steps.forEach((step, index) => {

        const completed =
            index < incident.current_step;

        const current = (
            index === incident.current_step &&
            incident.status === "UNDER_REVIEW"
        );

        const row = createElement(

            "div",

            `${completed ? "✓" : current ? "●" : "○"} ${
                index + 1
            }. ${step}`,

            completed
                ? "review-step completed-step"
                : current
                    ? "review-step current-step"
                    : "review-step"
        );

        container.appendChild(row);
    });

    incidentElement("acknowledgeIncident").disabled = (
        incidentBusy ||
        incident.status !== "UNDER_REVIEW" ||
        incident.current_step >= incident.steps.length
    );

    incidentElement("escalateIncident").disabled = (
        incidentBusy ||
        incident.status === "ENGINEER_REVIEW_REQUIRED"
    );


    // Direct dashboard actions still require
    // explicit confirmation.

    incidentElement("acknowledgeIncident").onclick =
        () => acknowledgeFromDashboard(
            incident.id,
            incident.current_step,
            incident.steps[incident.current_step]
        );

    incidentElement("escalateIncident").onclick =
        () => escalateFromDashboard(incident.id);


    const historyContainer =
        incidentElement("incidentHistory");

    historyContainer.replaceChildren();

    if (!history.events.length) {

        historyContainer.textContent =
            "No audit events.";

        return;
    }

    for (const event of history.events) {

        const row = createElement(
            "div",
            undefined,
            "audit-event"
        );

        row.append(

            createElement(
                "strong",
                event.event_type
            ),

            createElement(
                "small",
                `${new Date(
                    event.created_at
                ).toLocaleString()} · ${event.actor}`
            )
        );

        historyContainer.appendChild(row);
    }
}


// ======================================
// MANUAL DASHBOARD CONTROLS
// ======================================

async function acknowledgeFromDashboard(
    incidentId,
    expectedStep,
    step
) {

    if (incidentBusy) {
        return;
    }

    if (pendingIncidentAction) {

        incidentMessage(
            "Resolve the pending voice proposal first.",
            true
        );

        return;
    }

    const approved = window.confirm(
        `Acknowledge this simulated review step?\n\n${
            step
        }\n\nThis does not verify equipment safety.`
    );

    if (!approved) {
        return;
    }

    await updateIncident(

        `/api/incidents/${
            encodeURIComponent(incidentId)
        }/acknowledge`,

        {
            expected_step: expectedStep
        }
    );
}


async function escalateFromDashboard(incidentId) {

    if (incidentBusy) {
        return;
    }

    if (pendingIncidentAction) {

        incidentMessage(
            "Resolve the pending voice proposal first.",
            true
        );

        return;
    }

    const reason = window.prompt(
        "Enter a reason for authorized engineer review:"
    );

    if (!reason || !reason.trim()) {
        return;
    }

    if (reason.trim().length > 1000) {

        incidentMessage(
            "Reason must be at most 1000 characters.",
            true
        );

        return;
    }

    const approved = window.confirm(
        "Record a simulated engineer-review request? " +
        "No actual engineer will be notified."
    );

    if (!approved) {
        return;
    }

    await updateIncident(

        `/api/incidents/${
            encodeURIComponent(incidentId)
        }/escalate`,

        {
            reason: reason.trim()
        }
    );
}



async function updateIncident(path, body) {

    if (incidentBusy) {
        return;
    }

    incidentBusy = true;

    incidentElement(
        "acknowledgeIncident"
    ).disabled = true;

    incidentElement(
        "escalateIncident"
    ).disabled = true;

    try {

        const result = await incidentApi(path, {

            method: "POST",

            headers: {
                "Content-Type": "application/json"
            },

            body: JSON.stringify(body)
        });

        if (result.incident) {

            selectedIncident = result.incident.id;
        }

        incidentMessage(
            "Incident updated successfully."
        );

        addLog(
            "System",
            "Operator updated a simulated incident."
        );

    } catch (error) {

        incidentMessage(
            error.message,
            true
        );

    } finally {

        incidentBusy = false;

        await loadIncidents();

        // Refresh persistent incident statistics
        // after direct dashboard updates.

        if (
            typeof refreshIncidentAnalytics
            === "function"
        ) {

            await refreshIncidentAnalytics();
        }
    }
}



// ======================================
// WEBSOCKET EVENT INTEGRATION
// ======================================

function handleIncidentEvent(message) {

    if (typeof handleSopEvent === "function") {

        handleSopEvent(message);
    }

    switch (message.type) {

        case "tool_call":

        case "tool_result":

            displayToolActivity(message);

            break;


        case "incident_proposal":

            showIncidentProposal(message.proposal);

            break;


        case "incident_decision_result":

            handleIncidentDecision(message);

            break;
    }
}



function resetIncidentSession() {

    clearIncidentProposal(
        "No pending decision. Live session ended."
    );

    loadIncidents();
}


// ======================================
// INITIALIZATION
// ======================================

incidentElement("approveIncident").addEventListener(
    "click",
    () => submitIncidentDecision(true)
);

incidentElement("rejectIncident").addEventListener(
    "click",
    () => submitIncidentDecision(false)
);

incidentElement("refreshIncidents").addEventListener(
    "click",
    async () => {

        await loadIncidents();

        if (
            typeof refreshIncidentAnalytics
            === "function"
        ) {

            await refreshIncidentAnalytics();
        }
    }
);
clearIncidentProposal();

loadIncidents();
