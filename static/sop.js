
let sopRetrievalCount = 0;


const sopElement = (id) =>
    document.getElementById(id);


function createSopElement(tag, text, className) {

    const element = document.createElement(tag);

    if (text !== undefined) {

        element.textContent = text;
    }

    if (className) {

        element.className = className;
    }

    return element;
}


function appendSopList(container, title, values) {

    if (!Array.isArray(values) || !values.length) {

        return;
    }

    container.appendChild(

        createSopElement(

            "h4",

            title,

            "sop-list-title"
        )
    );

    const list = document.createElement("ol");

    list.className = "sop-guidance";

    for (const value of values) {

        list.appendChild(

            createSopElement("li", value)
        );
    }

    container.appendChild(list);
}


function renderSopDocument(documentData) {

    const card = createSopElement(

        "article",

        undefined,

        "sop-document"
    );

    const header = createSopElement(

        "div",

        undefined,

        "sop-document-header"
    );

    header.append(

        createSopElement(

            "strong",

            documentData.id,

            "sop-id"
        ),

        createSopElement(

            "span",

            `Version ${documentData.version}`,

            "muted"
        )
    );

    card.append(

        header,

        createSopElement(

            "h3",

            documentData.title
        ),

        createSopElement(

            "p",

            `Category: ${documentData.category}`,

            "muted"
        )
    );


    if (documentData.matched_keywords?.length) {

        card.appendChild(

            createSopElement(

                "p",

                `Matched keywords: ${
                    documentData.matched_keywords.join(", ")
                }`,

                "sop-keywords"
            )
        );
    }


    if (typeof documentData.relevance_score === "number") {

        card.appendChild(

            createSopElement(

                "p",

                `Keyword relevance score: ${
                    documentData.relevance_score
                }`,

                "muted"
            )
        );
    }


    appendSopList(

        card,

        "Applicable scenarios",

        documentData.applicable_scenarios
    );


    appendSopList(

        card,

        "Retrieved guidance",

        documentData.guidance
    );


    if (documentData.safety_notes?.length) {

        const safetyBox = createSopElement(

            "div",

            undefined,

            "sop-safety"
        );

        appendSopList(

            safetyBox,

            "Safety boundaries",

            documentData.safety_notes
        );

        card.appendChild(safetyBox);
    }


    if (documentData.engineer_review_required) {

        card.appendChild(

            createSopElement(

                "p",

                "Authorized engineer review required.",

                "sop-review-required"
            )
        );
    }


    card.appendChild(

        createSopElement(

            "small",

            `Source: ${
                documentData.source ||
                "GridPulse Training SOP Knowledge Base"
            }`,

            "muted"
        )
    );


    return card;
}


function handleSopEvent(message) {

    if (message.type !== "tool_result") {

        return;
    }

    const supportedTools = [

        "search_sop",

        "get_sop_details",

        "list_available_sops"
    ];

    if (!supportedTools.includes(message.name)) {

        return;
    }


    const result = message.result || {};

    const container = sopElement("sopResults");

    const status = sopElement("sopStatus");


    container.replaceChildren();


    if (!result.success) {

        status.textContent = "Retrieval failed";

        status.className = "sop-status sop-failed";

        sopElement("sopQuery").textContent =
            message.name;

        container.textContent =

            result.message ||

            result.error ||

            "SOP retrieval unavailable.";

        return;
    }


    sopRetrievalCount++;

    sopElement("sopCount").textContent =

        sopRetrievalCount;


    if (message.name === "search_sop") {

        sopElement("sopQuery").textContent =

            result.query || "SOP search";


        if (!result.grounded) {

            status.textContent = "No matching SOP";

            status.className =
                "sop-status sop-failed";

            container.textContent =

                result.message ||

                "No matching training procedure found.";

            return;
        }


        status.textContent =
            "SOP references retrieved";

        status.className =
            "sop-status sop-grounded";


        for (const documentData of result.results || []) {

            container.appendChild(

                renderSopDocument(documentData)
            );
        }

    } else if (message.name === "get_sop_details") {

        sopElement("sopQuery").textContent =

            result.sop?.id || "SOP details";

        status.textContent = "Document retrieved";

        status.className =
            "sop-status sop-grounded";

        if (result.sop) {

            container.appendChild(

                renderSopDocument(result.sop)
            );
        }

    } else {

        sopElement("sopQuery").textContent =

            "Available SOP catalogue";

        status.textContent =
            `${result.count} available documents`;

        status.className =
            "sop-status sop-grounded";

        for (const documentData of result.sops || []) {

            container.appendChild(

                renderSopDocument(documentData)
            );
        }
    }


    // Include retrieved reference IDs in the
    // existing shift conversation export.

    let references = [];

    if (result.results) {

        references = result.results;

    } else if (result.sop) {

        references = [result.sop];

    } else if (result.sops) {

        references = result.sops;
    }

    if (

        references.length &&

        typeof addLog === "function"
    ) {

        addLog(

            "System",

            "SOP references retrieved: " +

            references.map(

                item =>

                    `${item.id} v${item.version}`

            ).join(", ")
        );
    }
}


function requestSopCatalogue() {

    if (

        !socket ||

        socket.readyState !== WebSocket.OPEN
    ) {

        sopElement("sopStatus").textContent =

            "Connect Gemini Live first.";

        sopElement("sopStatus").className =
            "sop-status sop-failed";

        return;
    }

    const text =

        "List the available GridPulse training SOPs " +

        "using the list_available_sops tool.";

    socket.send(JSON.stringify({

        type: "text",

        text: text
    }));

    addLog("Operator (typed)", text);
}


sopElement("browseSops").addEventListener(

    "click",

    requestSopCatalogue
);
