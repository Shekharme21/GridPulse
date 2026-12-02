
# ⚡ GridPulse — AI-Powered Frontline Voice Copilot

### Team Recursive Minds | Build with Gemini 2026
### PS03 — Customer & Frontline Voice Agents

> **Gemini talks. Hard rules decide.**

![Python](https://img.shields.io/badge/Python-3.14-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688)
![Gemini](https://img.shields.io/badge/Google-Gemini%20Live-4285F4)
![SQLite](https://img.shields.io/badge/Database-SQLite-003B57)
![WebSockets](https://img.shields.io/badge/WebSockets-Real%20Time-orange)
![Tests](https://img.shields.io/badge/Regression%20Tests-80%20Passed-brightgreen)
![Evaluation](https://img.shields.io/badge/Evaluation-15%2F15-brightgreen)
![Deployment](https://img.shields.io/badge/Render-Deployed-46E3B7)
![Status](https://img.shields.io/badge/Status-Working%20Prototype-success)

---

## 🌐 Live Prototype

**GridPulse Live Dashboard**

https://gridpulse-recursive-minds-us.onrender.com/live

**Original Fault Classification Dashboard**

https://gridpulse-recursive-minds-us.onrender.com/

The application is hosted on Render in Virginia, USA.

The hosted prototype is protected by reviewer authentication. Authorized reviewers should obtain credentials through the approved private submission channel.

The free hosting instance may require additional startup time after a period of inactivity.

---

## 📖 Overview

GridPulse is a multilingual, AI-powered frontline voice copilot designed to improve incident reporting, fault classification, operational knowledge retrieval, and incident review workflows within a simulated power-grid environment.

Powered by Google Gemini Live API and Gemini Flash Lite, GridPulse enables operators to interact with a simulated power grid using natural voice conversations in English, Hindi, and Hinglish.

Unlike a conventional chatbot, GridPulse combines real-time conversational intelligence with structured backend tools, deterministic business rules, human-in-the-loop confirmation, incident persistence, and auditable workflows.

The objective is to demonstrate how conversational AI can assist frontline industrial personnel while preserving human authority, transparency, and accountability.

GridPulse does not connect to real electrical infrastructure or perform electrical control actions.

---

## 🎯 Problem Statement

Frontline industrial operators often encounter challenges such as:

- Manual and time-consuming incident reporting.
- Fragmented operational information.
- Difficulty retrieving relevant standard operating procedures.
- Language barriers between operators and digital systems.
- Repetitive navigation across multiple applications.
- Inconsistent incident documentation.
- Limited visibility into AI-generated decisions.
- Inadequate traceability during shift handovers.
- Risks associated with unrestricted AI-driven actions.

Traditional interfaces require operators to manually navigate dashboards, search documents, and update records.

GridPulse explores a voice-first approach that brings these workflows together within a single conversational interface.

---

## 💡 Our Solution

GridPulse provides a unified voice-enabled operational workspace that allows users to:

1. Communicate naturally with an AI voice copilot.
2. Retrieve simulated grid and feeder information.
3. Identify active alarms.
4. Classify reported faults.
5. Retrieve relevant operational knowledge.
6. Propose incident creation through voice.
7. Approve or reject proposed actions.
8. Follow controlled administrative review workflows.
9. Request authorized engineer review.
10. Review incident history and audit records.
11. Monitor agent performance and session intelligence.
12. Export analytics and shift handover reports.

The application follows a fundamental design principle:

**AI interprets and proposes. Deterministic policies validate. Humans authorize.**

---

## ✨ Key Features

### 1. Real-Time Gemini Live Voice Interaction

- Bidirectional audio streaming.
- Natural conversational voice experience.
- Native Gemini audio responses.
- English, Hindi, and Hinglish interaction.
- Browser microphone integration.
- AudioWorklet-based PCM audio processing.
- WebSocket-based real-time communication.
- Input and output transcription support.
- Real-time interruption and barge-in handling.
- Text input support alongside voice interaction.

### 2. AI-Powered Fault Classification

GridPulse uses Gemini Flash Lite to classify reported faults against the simulated power-grid dataset.

Classification capabilities include:

- Feeder identification.
- Substation identification.
- Validation against known grid identifiers.
- Structured JSON response handling.
- Ambiguous report handling.
- Qualitative confidence labels.
- Administrative review recommendations.
- Rejection of inconsistent or invalid feeder identifiers.

Without an API key, the original classification dashboard supports an explicitly labeled local demo matcher.

Gemini API errors are not silently presented as successful AI classifications.

### 3. Simulated Grid Monitoring

The prototype includes:

- 5 simulated substations.
- 8 simulated feeders.
- 7 normal feeders.
- 1 active simulated alarm.
- Grid summary retrieval.
- Individual feeder status retrieval.
- Active alarm monitoring.

All grid information is synthetic and intended for demonstration purposes.

### 4. Agentic Tool Orchestration

Gemini can invoke 14 registered backend tools to retrieve information and propose supported incident actions.

Tool execution is controlled through an allowlisted registry and validated dispatcher.

The language model is not given unrestricted access to arbitrary backend functions.

### 5. SOP Knowledge Retrieval

GridPulse includes eight versioned Standard Operating Procedure documents designed for the simulated operational environment.

Features include:

- Keyword-based knowledge retrieval.
- English and Hinglish search support.
- Relevant SOP identification.
- Versioned document references.
- Retrieval of detailed SOP content.
- Explicit handling of unmatched queries.
- Grounded knowledge responses.

### 6. Human-in-the-Loop Confirmation

Voice-driven incident changes require explicit browser-based confirmation.

The workflow ensures:

- Gemini proposes supported actions.
- The backend validates the proposal.
- The operator reviews the proposed action.
- The operator explicitly approves or rejects it.
- Approved actions are processed under deterministic policies.
- Rejected proposals do not modify incident state.

Voice alone cannot approve protected voice-generated proposals.

Confirmation tokens are temporary and validated by the backend.

### 7. Incident Management

GridPulse supports:

- Incident proposal and creation.
- Unique incident identifiers.
- Duplicate request protection.
- Incident status retrieval.
- Recent incident history.
- Administrative review steps.
- Controlled status transitions.
- Engineer review requests.
- Incident audit trails.
- SQLite-backed data storage.

Engineer review requests are simulated workflow records. The prototype does not contact an actual engineer or external notification system.

### 8. Session Intelligence

The Session Intelligence dashboard provides visibility into agent activity.

Tracked information includes:

- Total tool executions.
- Successful and failed tool executions.
- Backend execution times.
- Average tool execution latency.
- Voice-driven approval and rejection counts.
- SOP retrieval activity.
- Interruption counts.
- Session duration.

Session analytics are scoped to the current session.

### 9. Reporting and Export

GridPulse supports:

- Downloadable session analytics in JSON format.
- Shift handover reports in text format.
- Incident review information.
- Agent activity summaries.
- Audit history for incident workflows.

### 10. Secure Cloud Deployment

The hosted prototype includes:

- HTTP Basic Authentication.
- Signed session cookies.
- HttpOnly cookie protection.
- Secure cookies for HTTPS deployment.
- SameSite cookie protection.
- WebSocket authentication.
- Origin validation.
- Server-side environment variables.
- Concurrent WebSocket session limits.
- Session duration limits.
- Public health check endpoint.

These controls are designed for a password-protected prototype and are not a substitute for a production enterprise security architecture.

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    A[Frontline Operator] <-->|Voice and Text| B[GridPulse Web Dashboard]

    B <-->|HTTPS REST APIs| C[FastAPI Backend]
    B <-->|Secure WebSocket| D[Gemini Live Session Service]

    C --> E[Deployment Authentication]
    E --> F[Fault Classification Service]

    F <-->|Structured JSON| G[Gemini Flash Lite]

    D <-->|Real-Time Audio and Function Calls| H[Gemini Live API]

    D --> I[Tool Registry and Dispatcher]

    I --> J[Simulated Grid Service]
    I --> K[SOP Knowledge Service]
    I --> L[Incident Proposal Service]

    L --> M[Human Confirmation]
    M -->|Approve| N[Deterministic Policy Validation]
    M -->|Reject| O[No State Change]

    N --> P[Incident Management Service]

    C --> P

    P <--> Q[(SQLite Database)]
    P --> R[Incident Audit History]

    D --> S[Session Intelligence]
    I --> S
    S --> T[Analytics and Shift Handover Export]
```

### Architecture Layers

| Layer | Technology / Responsibility |
|---|---|
| Presentation | HTML, CSS, JavaScript |
| Audio Processing | Browser AudioWorklet and Web Audio API |
| Communication | HTTPS, REST APIs, WebSockets |
| Backend | Python and FastAPI |
| Voice Intelligence | Google Gemini Live API |
| Text Intelligence | Gemini Flash Lite |
| Agent Orchestration | Custom tool registry and dispatcher |
| Knowledge Retrieval | Versioned SOP documents |
| Business Logic | Deterministic policy services |
| Human Oversight | Browser confirmation workflow |
| Data Persistence | SQLite |
| Observability | Agent activity and session intelligence |
| Testing | Pytest and application evaluation suite |
| Deployment | Render cloud hosting |
| Version Control | Git and GitHub |

---

## 🧠 Gemini Integration

GridPulse integrates two complementary Gemini capabilities.

### Gemini Live API

Configured model:

`gemini-3.8-live`

Responsibilities:

- Real-time conversational voice interaction.
- Native audio input and output.
- Multilingual communication.
- Function calling.
- Context-aware information retrieval.
- Agentic workflow interaction.
- Interruption handling.

### Gemini Flash Lite

Configured model:

`gemini-3.5-flash-lite`

Responsibilities:

- Fault report interpretation.
- Feeder classification.
- Structured JSON responses.
- Ambiguity handling.
- Classification support during incident proposals.

Model IDs are configurable using environment variables.

Model availability, API quotas, and regional eligibility depend on Google's supported services and account configuration.

The current implementation uses the Gemini Developer API and Gemini Live API. Gemini Enterprise integration is identified as a potential future enhancement and is not part of the current implementation.

---

## 🛠️ Agentic Backend Tools

GridPulse exposes 14 registered tools.

| No. | Tool | Responsibility |
|---|---|---|
| 1 | `get_grid_summary` | Retrieve simulated grid overview |
| 2 | `get_feeder_status` | Retrieve individual feeder status |
| 3 | `get_active_alarms` | Retrieve active simulated alarms |
| 4 | `analyze_fault_report` | Classify a reported fault |
| 5 | `propose_incident` | Propose incident creation |
| 6 | `get_incident_status` | Retrieve incident details |
| 7 | `list_recent_incidents` | Retrieve recent incidents |
| 8 | `get_current_review_step` | Retrieve current review step |
| 9 | `propose_step_acknowledgment` | Propose review acknowledgment |
| 10 | `propose_engineer_review` | Propose engineer review |
| 11 | `get_incident_history` | Retrieve incident audit history |
| 12 | `search_sop` | Search SOP knowledge documents |
| 13 | `get_sop_details` | Retrieve detailed SOP information |
| 14 | `list_available_sops` | List available SOP documents |

Tool execution includes validation, execution timing, success or failure reporting, and controlled handling of unsupported requests.

---

## 📚 SOP Knowledge Base

| SOP ID | Document |
|---|---|
| GP-SOP-001 | Simulated Fault Reporting |
| GP-SOP-002 | Feeder Identification and Alarm Verification |
| GP-SOP-003 | Incident Documentation and Confirmation |
| GP-SOP-004 | Administrative Incident Review |
| GP-SOP-005 | Authorized Engineer Review Requests |
| GP-SOP-006 | Conflicting or Insufficient Information |
| GP-SOP-007 | Shift Handover and Audit Documentation |
| GP-SOP-008 | Simulation Safety and Operational Boundaries |

These SOPs are designed for the fictional training environment.

They are not real electrical operating procedures, utility-certified documents, or instructions for controlling electrical equipment.

---

## 🔐 Human-in-the-Loop Workflow

```mermaid
flowchart TD
    A[Operator Voice Request] --> B[Gemini Interpretation]
    B --> C[Registered Tool Invocation]
    C --> D[Validated Action Proposal]
    D --> E{Human Confirmation}

    E -->|Reject| F[Discard Proposal]
    E -->|Approve| G[Deterministic Policy Check]

    G -->|Invalid| H[Reject State Change]
    G -->|Valid| I[Execute Supported Action]

    I --> J[Update Incident Record]
    J --> K[Create Audit Event]
    K --> L[Refresh Operator Dashboard]
```

GridPulse intentionally separates conversational intelligence from state-changing business logic.

Gemini cannot independently bypass the confirmation mechanism for protected voice-generated proposals.

The backend enforces supported workflow transitions.

---

## 📋 Incident Review Lifecycle

The administrative incident workflow includes:

1. Confirm reported feeder and substation identifiers.
2. Review corresponding synthetic alarm records.
3. Document reported symptoms and uncertainties.
4. Prepare the incident for authorized engineer review.

Supported incident states include:

- `UNDER_REVIEW`
- `REVIEW_ACKNOWLEDGED`
- `ENGINEER_REVIEW_REQUIRED`

Incident transitions are governed by deterministic business rules.

Unsupported transitions and attempts to skip required review steps are rejected.

These steps are administrative training activities, not electrical isolation or equipment operation procedures.

---

## 🧰 Technology Stack

### Frontend

- HTML5
- CSS3
- JavaScript
- Web Audio API
- AudioWorklet
- WebSocket API
- Browser speech recognition and synthesis for the original dashboard

### Backend

- Python 3.14
- FastAPI
- Uvicorn
- Pydantic
- Google Gen AI SDK
- Python-dotenv
- WebSockets

### Artificial Intelligence

- Google Gemini Developer API
- Gemini Live API
- Gemini Flash Lite
- Function calling
- Structured JSON generation
- Multilingual voice interaction

### Data and Knowledge

- SQLite
- Versioned JSON-based SOP knowledge documents
- Simulated grid dataset
- Incident and audit records

### Security

- HTTP Basic Authentication
- HMAC-signed session cookies
- Secure WebSocket authentication
- Origin validation
- Environment-based credential management
- Tool allowlisting
- Human confirmation
- Deterministic policy validation

### Testing and Deployment

- Pytest
- Custom application evaluation suite
- Git
- GitHub
- Render
- HTTPS and WSS

---

## 📂 Project Structure

The following tree highlights the major project components.

```text
GridPulse/
│
├── main.py
├── server.py
├── live_service.py
├── index.html
├── live.html
├── requirements.txt
├── README.md
├── .env.example
├── .gitignore
├── start_gridpulse.bat
├── run_evaluation.bat
│
├── static/
│   ├── live.css
│   ├── live.js
│   ├── pcm-worklet.js
│   ├── incidents.css
│   ├── incidents.js
│   ├── sop.css
│   ├── sop.js
│   ├── analytics.css
│   └── analytics.js
│
├── services/
│   ├── grid_service.py
│   ├── tool_registry.py
│   ├── tool_dispatcher.py
│   ├── policy_service.py
│   ├── incident_service.py
│   ├── confirmation_service.py
│   ├── deployment_security.py
│   └── Additional service modules
│
├── repositories/
│   └── incident_repository.py
│
├── routes/
│   └── incident_routes.py
│
├── tests/
│   └── Automated regression test suites
│
├── evaluation/
│   └── evaluate.py
│
└── data/
    └── gridpulse.db
        (Automatically generated at runtime)
```

Environment files, virtual environments, generated databases, and local evaluation outputs are excluded from version control.

---

## 🚀 Local Installation

### Prerequisites

- Python 3.14, the tested development version
- Git
- Chrome or Microsoft Edge
- Working microphone
- Internet connectivity
- Google Gemini API key for AI-powered features

### Step 1: Clone the repository

```bash
git clone https://github.com/Shekharme21/GridPulse.git
cd GridPulse
```

To explicitly select the deployed implementation:

```bash
git checkout feature/render-deployment
```

### Step 2: Create a virtual environment

```bash
python -m venv .venv
```

Activate on Windows CMD:

```cmd
.venv\Scripts\activate.bat
```

Activate on Linux or macOS:

```bash
source .venv/bin/activate
```

### Step 3: Install dependencies

```bash
python -m pip install -r requirements.txt
```

Verify installed dependencies:

```bash
python -m pip check
```

### Step 4: Configure environment variables

Copy the example environment file.

Windows CMD:

```cmd
copy .env.example .env
```

Linux or macOS:

```bash
cp .env.example .env
```

Update `.env` with the following configuration:

```env
GEMINI_API_KEY=your_google_gemini_api_key
GEMINI_MODEL=gemini-3.5-flash-lite
GEMINI_LIVE_MODEL=gemini-3.8-live

GRIDPULSE_REQUIRE_AUTH=false
GRIDPULSE_DEMO_USER=
GRIDPULSE_DEMO_PASSWORD=
GRIDPULSE_ALLOWED_ORIGINS=
```

Generate a Gemini API key through Google AI Studio:

https://aistudio.google.com/apikey

Never commit the `.env` file or expose actual credentials.

### Step 5: Start the application

```bash
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Alternatively, on Windows:

```cmd
start_gridpulse.bat
```

### Step 6: Open the dashboards

| Interface | Local URL |
|---|---|
| Original Dashboard | http://127.0.0.1:8000/ |
| Gemini Live Dashboard | http://127.0.0.1:8000/live |
| Swagger API Documentation | http://127.0.0.1:8000/docs |
| Application Health | http://127.0.0.1:8000/api/health |
| Deployment Health | http://127.0.0.1:8000/healthz |

The Gemini Live dashboard is the recommended interface for exploring the complete prototype.

---

## 🎙️ Example Voice Prompts

### Grid Monitoring

> What is the current status of the power grid?

> Which feeders currently have active alarms?

> What is the status of feeder F3 in substation B?

### Multilingual Interaction

> Substation B ke feeder F3 ka current status batao.

> कौन से फीडर में अलार्म है?

### Knowledge Retrieval

> Find the relevant SOP for feeder identification and alarm verification.

> What is the procedure for documenting a simulated incident?

### Incident Management

> Create a training incident for abnormal readings at feeder F3 in substation B.

> Show me the recent incidents.

> What is the current review step for this incident?

> Propose acknowledgment of the current review step.

> Request authorized engineer review for this incident.

> Show me the incident history.

Approve or reject protected proposals using the browser confirmation controls.

---

## 🔌 API Reference

### Application Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Original classification dashboard |
| GET | `/live` | Gemini Live dashboard |
| GET | `/healthz` | Deployment health check |
| GET | `/api/health` | Application health information |
| GET | `/api/grid` | Simulated grid information |
| POST | `/api/analyze` | Fault report classification |
| WS | `/ws/live` | Real-time Gemini Live session |

### Incident Management Endpoints

| Method | Endpoint |
|---|---|
| POST | `/api/incidents/propose` |
| POST | `/api/incidents/confirm` |
| GET | `/api/incidents` |
| GET | `/api/incidents/{incident_id}` |
| GET | `/api/incidents/{incident_id}/review` |
| POST | `/api/incidents/{incident_id}/acknowledge` |
| POST | `/api/incidents/{incident_id}/escalate` |
| GET | `/api/incidents/{incident_id}/history` |

### Example Fault Classification Request

```json
{
  "report": "Abnormal reading at feeder F3 in substation B"
}
```

Expected classification for this simulated scenario:

```json
{
  "section": "Substation B / Feeder 3",
  "confidence": "High match",
  "source": "Gemini classification"
}
```

The actual API response also includes administrative review steps.

Confidence labels represent qualitative matching information and are not calibrated statistical probabilities.

---

## 🧪 Testing and Evaluation

GridPulse includes automated regression testing and an application evaluation framework.

### Automated Regression Tests

Latest recorded result:

```text
................................................................................
80 passed in 5.10s
```

| Test Category | Tests |
|---|---:|
| Core application and APIs | 10 |
| Tool registration and execution | 12 |
| Incident management | 20 |
| Incident API workflows | 16 |
| Live confirmation workflows | 10 |
| SOP knowledge retrieval | 12 |
| **Total** | **80** |

Run the test suite:

```bash
python -m pytest tests -q
```

For the original local regression suite, ensure hosted authentication is disabled.

Windows CMD:

```cmd
set GRIDPULSE_REQUIRE_AUTH=false
```

Do not disable authentication on the deployed Render service.

### Application Evaluation

Latest recorded evaluation result:

```text
15 / 15 application evaluation checks passed
```

Evaluation coverage includes:

- Application health.
- Simulated grid validation.
- Original dashboard structure.
- Live dashboard structure.
- Static frontend assets.
- Incident API availability.
- Incident audit history.
- Registered tool validation.
- SOP knowledge coverage.
- English knowledge retrieval.
- Hinglish knowledge retrieval.
- Unknown SOP handling.
- Unrelated query handling.
- Safety-oriented knowledge retrieval.
- Unauthorized tool absence.

With the local server running and a sample incident available, execute:

```bash
python evaluation/evaluate.py
```

Alternatively, use:

```cmd
run_evaluation.bat
```

These evaluations validate application structure, deterministic behaviours, knowledge retrieval, and workflow functionality. They do not constitute a comprehensive Gemini model accuracy or production safety evaluation.

---

## 📊 Prototype Validation Results

| Metric | Recorded Result |
|---|---:|
| Automated regression tests | 80 / 80 |
| Application evaluation checks | 15 / 15 |
| Registered agentic tools | 14 |
| Versioned SOP documents | 8 |
| Simulated substations | 5 |
| Simulated feeders | 8 |
| Supported demonstration languages | English, Hindi, Hinglish |

### Observed Cloud Tool Execution

Measurements captured during successful Render cloud testing:

| Tool | Observed Execution Time |
|---|---:|
| Grid summary | 0–2 ms |
| Active alarm retrieval | 0 ms |
| Feeder status retrieval | 0 ms |
| Recent incident retrieval | 1 ms |
| Review step proposal | 2 ms |
| Current review step retrieval | 1 ms |
| Engineer review proposal | 1 ms |
| Incident status retrieval | 2 ms |
| AI-powered incident proposal | 836 ms |

The incident proposal measurement includes Gemini classification processing.

Zero-millisecond entries reflect the resolution of the recorded timing measurements.

These are individual observed backend tool execution measurements, not averages from a controlled performance benchmark or end-to-end voice response latency measurements.

---

## ☁️ Cloud Deployment

GridPulse is deployed using Render.

### Deployment Configuration

| Parameter | Configuration |
|---|---|
| Hosting Provider | Render |
| Region | Virginia, USA |
| Runtime | Python 3 |
| Python Version | 3.14.0 |
| Instance Type | Free |
| Deployment Branch | `feature/render-deployment` |
| Application Server | Uvicorn |
| Workers | 1 |
| Health Check Path | `/healthz` |

### Build Command

```bash
pip install -r requirements.txt
```

### Start Command

```bash
python -m uvicorn main:app --host 0.0.0.0 --port $PORT --workers 1
```

### Required Environment Variables

| Variable | Purpose |
|---|---|
| `PYTHON_VERSION` | Python runtime version |
| `GEMINI_API_KEY` | Gemini API authentication |
| `GEMINI_MODEL` | Text classification model |
| `GEMINI_LIVE_MODEL` | Real-time voice model |
| `GRIDPULSE_REQUIRE_AUTH` | Enable hosted authentication |
| `GRIDPULSE_DEMO_USER` | Authorized reviewer username |
| `GRIDPULSE_DEMO_PASSWORD` | Secure reviewer password |
| `GRIDPULSE_ALLOWED_ORIGINS` | Additional permitted browser origins |

Actual API keys and passwords are stored securely in the hosting environment and are not included in this repository.

### Cloud Validation

The following capabilities have been successfully verified through hosted application logs:

- HTTP authentication.
- WebSocket authentication.
- Gemini Live connectivity.
- Gemini Flash Lite classification.
- Grid summary retrieval.
- Active alarm retrieval.
- Feeder status retrieval.
- Incident proposal.
- Incident record retrieval.
- Administrative review step acknowledgment.
- Engineer review proposal.
- Incident audit history retrieval.
- Gemini Live reconnection.

### Deployment Challenges Resolved

During deployment, the team addressed:

1. Cloud environment configuration.
2. Browser WebSocket authentication failures.
3. Signed session cookie implementation.
4. Gemini structured response parsing.
5. Gemini API location restrictions affecting the initial hosting environment.
6. Successful redeployment in Render's Virginia region.

Both Gemini Live and Gemini text classification were subsequently verified on the new cloud deployment.

---

## 🛡️ Safety, Security and Responsible AI

GridPulse is designed around bounded and accountable AI interaction.

### Safety Principles

- AI does not control electrical equipment.
- AI cannot initiate real electrical switching operations.
- AI cannot independently approve protected voice-generated incident proposals.
- Supported tools are explicitly registered and validated.
- Incident state changes follow deterministic policy rules.
- Ambiguous reports are handled without inventing feeder identities.
- Human oversight is retained for protected voice-driven actions.
- Incident changes are recorded through audit events.
- Knowledge retrieval uses a defined training SOP collection.

### Security Principles

- API credentials remain server-side.
- Secret files are excluded from Git.
- Hosted access requires authentication.
- Browser sessions use signed cookies.
- WebSocket access is authenticated and origin-validated.
- Unsupported tool execution is rejected.
- Hosted session concurrency and duration are limited.

This is a demonstration-level security implementation.

The prototype uses shared reviewer authentication rather than enterprise identity management, individual role-based access control, or a production multi-tenant authorization system.

---

## 📈 Potential Business Impact

GridPulse demonstrates the potential of voice-enabled AI for frontline operational workflows.

Potential benefits include:

- Reduced manual navigation across operational applications.
- Faster access to relevant incident information.
- Improved multilingual accessibility.
- More consistent incident documentation.
- Simplified knowledge discovery.
- Better operator visibility into AI-driven actions.
- Improved shift handover information.
- Increased accountability through human confirmation and audit trails.

These benefits represent intended outcomes. Quantitative business productivity improvements have not yet been established through real-world field trials.

---

## 💎 Innovation and Differentiation

GridPulse combines capabilities that are often implemented separately:

| Conventional Approach | GridPulse Approach |
|---|---|
| Manual data entry | Conversational voice interaction |
| Static information display | Agentic backend tool retrieval |
| Generic chatbot responses | Simulated grid and SOP-grounded context |
| AI-generated suggestions | Structured action proposals |
| Unrestricted automation | Human-confirmed state changes |
| Fragmented incident records | Integrated incident workflows |
| Limited AI visibility | Session Intelligence |
| Manual handover summaries | Exportable shift handover reports |

The main innovation is the separation of AI interpretation, deterministic execution, and human authorization within a unified voice-first interface.

---

## ⚠️ Known Limitations

- GridPulse uses fictional power-grid data.
- No connection to real SCADA, utility, or electrical control systems exists.
- SOP documents are training references, not utility-certified procedures.
- The application does not perform real electrical operations.
- Engineer review requests do not send actual external notifications.
- Confidence labels are qualitative, not calibrated probabilities.
- Gemini connectivity depends on API availability, quota, and regional eligibility.
- Free Render hosting may sleep after inactivity.
- SQLite data on free hosting is not guaranteed to survive service restarts, spin-downs, or redeployments.
- Reviewer authentication is shared and intended for demonstration purposes.
- Session analytics are reset between sessions.
- The original dashboard's browser speech recognition may use the browser vendor's online speech service.
- The current implementation is not a production-certified industrial safety system.
- Gemini Enterprise integration has not been implemented.

---

## 🔮 Future Roadmap

Potential future enhancements include:

### Phase 1 — Enterprise Readiness

- Gemini Enterprise integration.
- Enterprise identity management.
- Individual operator authentication.
- Role-based access control.
- Stronger authorization controls.
- Centralized monitoring and observability.

### Phase 2 — Infrastructure Improvements

- Managed persistent database.
- Durable incident storage.
- Improved session scalability.
- Distributed application services.
- Enhanced availability and recovery mechanisms.
- Comprehensive API rate limiting.

### Phase 3 — Advanced Knowledge and Evaluation

- Semantic knowledge retrieval.
- Expanded approved SOP libraries.
- Version-controlled knowledge management.
- Model accuracy evaluation.
- Multilingual performance benchmarking.
- Controlled usability and productivity studies.

### Phase 4 — Industry Integration

- Integration with authorized incident management platforms.
- Read-only operational data integration.
- External notification and engineer review workflows.
- Enterprise audit reporting.
- Controlled deployment following domain-specific safety validation.

These are proposed enhancements, not features of the current prototype.

---

## 👥 Team

### Recursive Minds

**Project:** GridPulse

**Hackathon:** Build with Gemini 2026

**Challenge:** PS03 — Customer & Frontline Voice Agents

Our focus is to explore how real-time conversational AI, structured agentic tools, deterministic policies, and human oversight can work together to improve frontline digital experiences.

---

## 🙏 Acknowledgments

- Google Gemini API
- Google Cloud
- Build with Gemini
- Hack2skill
- YourStory
- FastAPI
- Render
- The open-source Python ecosystem

---

## ⚖️ Disclaimer

GridPulse is a hackathon and training prototype intended exclusively for simulated industrial workflows.

It must not be used to make real electrical switching decisions, operate electrical equipment, replace authorized engineering judgment, or provide real-world electrical safety instructions.

No production safety, regulatory, or industrial certification is claimed.

Users remain responsible for obtaining appropriate authorization, domain-specific validation, and professional oversight before any real-world integration.

---

## ⭐ Project Philosophy

> Voice-first interaction.
>
> Structured intelligence.
>
> Deterministic execution.
>
> Human authorization.
>
> Transparent accountability.

### Gemini talks. Hard rules decide.

**Built by Team Recursive Minds for Build with Gemini 2026.**
