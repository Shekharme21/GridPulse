
let socket = null;

let captureContext = null;

let playbackContext = null;

let microphone = null;

let mediaSource = null;

let workletNode = null;

let silentGain = null;

let nextPlaybackTime = 0;

let activeSources = new Set();

let logs = [];

let interruptions = 0;

let generation = 0;

let lastSpeaker = null;

let lastLogElement = null;


const $ = (id) => document.getElementById(id);


// ======================================
// CONVERSATION AND SHIFT LOG
// ======================================

function addLog(speaker, text) {

    if (!text) return;

    const time = new Date().toLocaleTimeString();

    const transcript = $("transcript");

    if (logs.length === 0) {

        transcript.replaceChildren();
    }

    if (
        lastSpeaker === speaker
        && lastLogElement
        && speaker !== "System"
        && speaker !== "Operator (typed)"
    ) {

        const previous = logs[logs.length - 1];

        previous.text += text;

        lastLogElement.textContent =
            `${previous.time} | ${speaker}: ${previous.text}`;

    } else {

        const entry = document.createElement("div");

        entry.className =
            "log-entry " + speaker.toLowerCase();

        entry.textContent =
            `${time} | ${speaker}: ${text}`;

        transcript.appendChild(entry);

        logs.push({
            time,
            speaker,
            text
        });

        lastSpeaker = speaker;

        lastLogElement = entry;
    }

    transcript.scrollTop = transcript.scrollHeight;
}


// ======================================
// SIMULATED GRID MONITORING
// ======================================

async function loadGrid() {

    try {

        const response = await fetch("/api/grid");

        if (!response.ok) {

            throw new Error("Unable to load grid");
        }

        const data = await response.json();

        const feeders = Array.isArray(data)
            ? data
            : data.feeders;

        if (!Array.isArray(feeders)) {

            throw new Error("Invalid feeder data");
        }

        const container = $("gridList");

        container.replaceChildren();

        for (const feeder of feeders) {

            const row = document.createElement("div");

            row.className = "feeder";

            const left = document.createElement("div");

            const name = document.createElement("strong");

            name.textContent =
                feeder.id || feeder.name || "Feeder";

            const station = document.createElement("small");

            station.textContent =
                `Substation ${feeder.station ?? feeder.substation ?? "—"}`;

            left.append(name, station);

            const status = document.createElement("strong");

            const statusText = String(
                feeder.status || "Unknown"
            );

            status.textContent = statusText;

            status.className =
                statusText.toLowerCase() === "normal"
                    ? "normal"
                    : "alarm";

            row.append(left, status);

            container.appendChild(row);
        }

    } catch (error) {

        $("gridList").textContent = error.message;
    }
}


// ======================================
// MICROPHONE STREAMING
// ======================================

async function startMicrophone(currentGeneration) {

    if (!navigator.mediaDevices?.getUserMedia) {

        throw new Error(
            "Microphone access is unavailable. Use localhost."
        );
    }

    const stream =
        await navigator.mediaDevices.getUserMedia({

            audio: {
                channelCount: 1,
                echoCancellation: true,
                noiseSuppression: true,
                autoGainControl: true
            }
        });

    if (currentGeneration !== generation) {

        stream.getTracks().forEach(
            track => track.stop()
        );

        return;
    }

    microphone = stream;

    captureContext = new AudioContext({
        sampleRate: 16000
    });

    await captureContext.resume();

    if (captureContext.sampleRate !== 16000) {

        throw new Error(
            "Browser does not support 16 kHz audio context."
        );
    }

    await captureContext.audioWorklet.addModule(
        "/static/pcm-worklet.js"
    );

    if (currentGeneration !== generation) {
        return;
    }

    mediaSource =
        captureContext.createMediaStreamSource(
            microphone
        );

    workletNode = new AudioWorkletNode(
        captureContext,
        "pcm-processor"
    );

    workletNode.port.onmessage = (event) => {

        if (
            currentGeneration === generation
            && socket
            && socket.readyState === WebSocket.OPEN
            && socket.bufferedAmount < 64000
        ) {

            socket.send(event.data);
        }
    };

    silentGain = captureContext.createGain();

    silentGain.gain.value = 0;

    mediaSource.connect(workletNode);

    workletNode.connect(silentGain);

    silentGain.connect(captureContext.destination);

    $("voiceStatus").textContent = "Listening...";

    $("waveform").classList.add("active");

    addLog("System", "Microphone streaming started.");
}


// ======================================
// NATIVE GEMINI AUDIO PLAYBACK
// ======================================

function playAudio(arrayBuffer) {

    if (!playbackContext) return;

    const view = new DataView(arrayBuffer);

    const sampleCount = Math.floor(
        view.byteLength / 2
    );

    if (!sampleCount) return;

    const buffer = playbackContext.createBuffer(
        1,
        sampleCount,
        24000
    );

    const channel = buffer.getChannelData(0);

    for (let i = 0; i < sampleCount; i++) {

        channel[i] =
            view.getInt16(i * 2, true) / 32768;
    }

    const source =
        playbackContext.createBufferSource();

    source.buffer = buffer;

    source.connect(playbackContext.destination);

    const startTime = Math.max(
        playbackContext.currentTime,
        nextPlaybackTime
    );

    source.start(startTime);

    nextPlaybackTime =
        startTime + buffer.duration;

    activeSources.add(source);

    $("voiceStatus").textContent =
        "Gemini speaking...";

    source.onended = () => {

        activeSources.delete(source);

        source.disconnect();

        if (activeSources.size === 0 && socket) {

            $("voiceStatus").textContent =
                "Listening...";
        }
    };
}


// ======================================
// NATIVE BARGE-IN
// ======================================

function stopPlayback() {

    for (const source of activeSources) {

        source.onended = null;

        try {

            source.stop();

            source.disconnect();

        } catch (error) {

            // Source may have already stopped.
        }
    }

    activeSources.clear();

    nextPlaybackTime = playbackContext
        ? playbackContext.currentTime
        : 0;
}


// ======================================
// WEBSOCKET MESSAGE HANDLING
// ======================================

function handleMessage(event, currentGeneration) {

    if (currentGeneration !== generation) {
        return;
    }

    if (event.data instanceof ArrayBuffer) {

        playAudio(event.data);

        return;
    }

    const message = JSON.parse(event.data);


    // ==================================
    // SESSION ANALYTICS INTEGRATION
    // ==================================

    if (typeof handleAnalyticsEvent === "function") {

        handleAnalyticsEvent(message);
    }


    // ==================================
    // INCIDENT AND SOP INTEGRATION
    // ==================================

    if (typeof handleIncidentEvent === "function") {

        handleIncidentEvent(message);
    }


    switch (message.type) {

        case "connected":

            $("connectionStatus").textContent =
                "Online";

            $("modelName").textContent =
                message.model;

            $("connectionTime").textContent =
                `${message.connection_ms} ms`;

            $("voiceStatus").textContent =
                "Connecting microphone...";

            $("sendButton").disabled = false;

            addLog(
                "System",
                "Gemini Live session established."
            );

            startMicrophone(currentGeneration)
                .catch(error => {

                    if (currentGeneration === generation) {

                        $("errorMessage").textContent =
                            error.message;

                        disconnect();
                    }
                });

            break;


        case "transcript":

            addLog(
                message.speaker,
                message.text
            );

            break;


        case "interrupted":

            stopPlayback();

            interruptions++;

            $("interruptCount").textContent =
                interruptions;

            $("voiceStatus").textContent =
                "Interrupted — listening";

            addLog(
                "System",
                "Native barge-in detected. Playback stopped."
            );

            break;


        case "turn_complete":

            lastSpeaker = null;

            lastLogElement = null;

            if (activeSources.size === 0) {

                $("voiceStatus").textContent =
                    "Listening...";
            }

            break;


        case "error":

            $("errorMessage").textContent =
                message.message;

            addLog("System", message.message);

            disconnect();

            break;
    }
}


// ======================================
// CONNECT GEMINI LIVE SESSION
// ======================================

async function connect() {

    if (socket) return;

    generation++;

    const currentGeneration = generation;

    $("connectButton").disabled = true;

    $("disconnectButton").disabled = false;

    $("errorMessage").textContent = "";

    $("connectionStatus").textContent =
        "Connecting";

    $("voiceStatus").textContent =
        "Establishing Gemini Live session...";

    try {

        playbackContext = new AudioContext({
            sampleRate: 24000
        });

        await playbackContext.resume();

        if (currentGeneration !== generation) {
            return;
        }

        nextPlaybackTime = 0;

        const protocol = location.protocol === "https:"
            ? "wss:"
            : "ws:";

        socket = new WebSocket(
            `${protocol}//${location.host}/ws/live`
        );

        socket.binaryType = "arraybuffer";

        socket.onmessage = (event) => {

            handleMessage(
                event,
                currentGeneration
            );
        };

        socket.onerror = () => {

            if (currentGeneration !== generation) {
                return;
            }

            $("errorMessage").textContent =
                "WebSocket connection failed.";
        };

        socket.onclose = () => {

            if (currentGeneration === generation) {

                disconnect();
            }
        };

    } catch (error) {

        if (currentGeneration === generation) {

            $("errorMessage").textContent =
                error.message;

            disconnect();
        }
    }
}


// ======================================
// DISCONNECT AND RESOURCE CLEANUP
// ======================================

function disconnect() {

    generation++;

    stopPlayback();

    if (microphone) {

        microphone.getTracks().forEach(
            track => track.stop()
        );

        microphone = null;
    }

    if (workletNode) {

        workletNode.port.onmessage = null;

        workletNode.disconnect();

        workletNode = null;
    }

    if (mediaSource) {

        mediaSource.disconnect();

        mediaSource = null;
    }

    if (silentGain) {

        silentGain.disconnect();

        silentGain = null;
    }

    if (captureContext) {

        captureContext.close().catch(() => {});

        captureContext = null;
    }

    if (playbackContext) {

        playbackContext.close().catch(() => {});

        playbackContext = null;
    }

    if (socket) {

        socket.close();

        socket = null;
    }

    $("connectionStatus").textContent =
        "Offline";

    $("voiceStatus").textContent =
        "Session ended";

    $("connectButton").disabled = false;

    $("disconnectButton").disabled = true;

    $("sendButton").disabled = true;

    $("waveform").classList.remove("active");

    addLog("System", "Live session ended.");


    // ==================================
    // STOP SESSION ANALYTICS
    // ==================================

    if (typeof endAnalyticsSession === "function") {

        endAnalyticsSession();
    }


    // ==================================
    // RESET PENDING INCIDENT DECISIONS
    // ==================================

    if (typeof resetIncidentSession === "function") {

        resetIncidentSession();
    }
}


// ======================================
// TYPED OPERATOR MESSAGES
// ======================================

function sendText() {

    const input = $("textMessage");

    const text = input.value.trim();

    if (!text) return;

    if (
        socket
        && socket.readyState === WebSocket.OPEN
    ) {

        socket.send(JSON.stringify({

            type: "text",

            text: text
        }));

        addLog("Operator (typed)", text);

        input.value = "";
    }
}


// ======================================
// SHIFT HANDOVER EXPORT
// ======================================

function exportLogs() {

    const content = logs.map(log =>

        `${log.time} | ${log.speaker}: ${log.text}`

    ).join("\n");

    const blob = new Blob(
        [content],
        { type: "text/plain" }
    );

    const url = URL.createObjectURL(blob);

    const link = document.createElement("a");

    link.href = url;

    link.download =
        "GridPulse-Shift-Handover.txt";

    link.click();

    URL.revokeObjectURL(url);
}


// ======================================
// EVENT LISTENERS
// ======================================

$("connectButton").addEventListener(
    "click",
    connect
);


$("disconnectButton").addEventListener(
    "click",
    disconnect
);


$("sendButton").addEventListener(
    "click",
    sendText
);


$("textMessage").addEventListener(
    "keydown",
    event => {

        if (event.key === "Enter") {

            sendText();
        }
    }
);


$("exportButton").addEventListener(
    "click",
    exportLogs
);


window.addEventListener(
    "beforeunload",
    () => {

        if (socket) disconnect();
    }
);


// ======================================
// INITIALIZATION
// ======================================

loadGrid();
