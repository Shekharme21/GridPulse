
import urllib.error
import urllib.request

import os
import json
import re

from http.server import (
    ThreadingHTTPServer,
    SimpleHTTPRequestHandler
)

from pathlib import Path


os.chdir(Path(__file__).parent)


# Load existing local configuration.
if Path(".env").exists():

    for line in Path(".env").read_text().splitlines():

        if "=" in line and not line.startswith("#"):

            k, v = line.split("=", 1)

            os.environ.setdefault(
                k.strip(),
                v.strip()
            )


# ==========================================
# Simulated grid data
# ==========================================


GRID = [

    dict(
        id=f"F{i}",
        station=s,
        status="Alarm" if i == 3 else "Normal",
        reading=(
            "Simulated alarm"
            if i == 3
            else "Within demo range"
        )
    )

    for i, s in enumerate(
        ["A", "A", "B", "B", "C", "D", "E", "E"],
        1
    )
]


# ==========================================
# Safe Gemini API error diagnostics
# ==========================================


def log_gemini_http_error(error, model):

    status = "UNKNOWN"

    category = "Unclassified upstream error"

    try:

        raw = error.read(65536)

        payload = json.loads(
            raw.decode("utf-8", errors="replace")
        )

        details = payload.get("error", {})

        upstream_status = details.get(
            "status", ""
        )

        if (
            isinstance(upstream_status, str)
            and re.fullmatch(
                r"[A-Z_]{1,64}",
                upstream_status
            )
        ):

            status = upstream_status

        message = str(
            details.get("message", "")
        ).lower()

        if (
            "location" in message
            or "country" in message
            or "region" in message
        ):

            category = "Possible location restriction"

        elif (
            "api key" in message
            or "api_key" in message
        ):

            category = "API key or key restriction"

        elif (
            "quota" in message
            or "rate limit" in message
        ):

            category = "Quota or rate limit"

        elif (
            "billing" in message
            or "payment" in message
            or "credits" in message
        ):

            category = "Billing or account eligibility"

        elif (
            error.code == 404
            or "not found" in message
            or "not supported" in message
        ):

            category = "Model or endpoint availability"

        elif error.code == 403:

            category = "Permission denied"

        elif error.code == 503:

            category = "Temporary service unavailable"

    except (
        ValueError,
        TypeError,
        AttributeError,
        OSError
    ):

        pass

    # Never print credentials, request headers,
    # report contents or raw API error bodies.
    print(
        "Gemini classification API error:",
        f"HTTP={error.code}",
        f"status={status}",
        f"model={model}",
        f"category={category}",
        flush=True
    )


# ==========================================
# Fault classification
# ==========================================


def analyze(report):

    key = os.getenv("GEMINI_API_KEY")

    if key:
        key = key.strip()

    source = "Local demo matcher"

    match = re.search(
        r"\b(?:feeder\s*[- ]?|f)([1-8])\b",
        report,
        re.I
    )

    station = re.search(
        r"\b(?:substation|station)\s+([A-E])\b",
        report,
        re.I
    )

    candidates = [

        x for x in GRID

        if (
            not match
            or x["id"] == f"F{match[1]}"
        )

        and (
            not station
            or x["station"] == station[1].upper()
        )
    ]

    chosen = (
        candidates[0]["id"]
        if len(candidates) == 1
        else None
    )

    if key:

        model = os.getenv(
            "GEMINI_MODEL",
            "gemini-3.8-flash"
        ).strip()

        if not re.fullmatch(r"[\w.-]+", model):

            raise ValueError(
                "Invalid Gemini model configuration"
            )

        prompt = (
            "Classify a fictional training report "
            "against this fictional grid. "
            "Return exactly one JSON object. "
            'The required format is {"feeder": "F3"}. '
            "The feeder must be one of F1, F2, F3, "
            "F4, F5, F6, F7, F8, or null if ambiguous. "
            'For an ambiguous report return {"feeder": null}. '
            "Do not return an array or list. "
            "Do not return markdown or explanations. "
            "Never give electrical instructions. "
            "Grid: "
            + json.dumps(GRID)
            + " Report: "
            + json.dumps(report)
        )
        

        request_body = {

            "contents": [

                {
                    "parts": [
                        {"text": prompt}
                    ]
                }
            ],

                       "generationConfig": {

                "responseMimeType":
                    "application/json",

                "responseJsonSchema": {

                    "type": "object",

                    "properties": {

                        "feeder": {

                            "type": ["string", "null"],

                            "description": (
                                "One of F1 through F8, "
                                "or null if ambiguous."
                            )
                        }
                    },

                    "required": ["feeder"]
                }
            }
        }

        req = urllib.request.Request(

            (
                "https://generativelanguage.googleapis.com"
                f"/v1beta/models/{model}:generateContent"
            ),

            data=json.dumps(
                request_body
            ).encode(),

            headers={

                "x-goog-api-key": key,

                "Content-Type":
                    "application/json"
            }
        )

        print(
            "Gemini classification request:",
            f"model={model}",
            flush=True
        )

        try:

            with urllib.request.urlopen(
                req,
                timeout=30
            ) as response:

                data = json.load(response)

        except urllib.error.HTTPError as error:

            log_gemini_http_error(
                error,
                model
            )

            raise

        except urllib.error.URLError:

            print(
                "Gemini classification network error",
                flush=True
            )

            raise

        
        result = json.loads(

            data["candidates"][0]
                ["content"]["parts"][0]["text"]
        )

        # Normalize a single-object JSON array.
        if isinstance(result, list):

            print(
                "Gemini returned a JSON array:",
                f"items={len(result)}",
                flush=True
            )

            if (
                len(result) == 1
                and isinstance(result[0], dict)
            ):

                result = result[0]

            else:

                result = {"feeder": None}

        # Validate the response structure.
        if not isinstance(result, dict):

            print(
                "Unexpected Gemini response structure:",
                type(result).__name__,
                flush=True
            )

            result = {"feeder": None}

        proposed = result.get("feeder")

        # Validate the feeder identifier.
        if isinstance(proposed, str):

            proposed = proposed.strip().upper()

            if not re.fullmatch(
                r"F[1-8]",
                proposed
            ):

                proposed = None

        else:

            proposed = None


        chosen = (

            proposed

            if proposed in [
                x["id"] for x in candidates
            ]

            else None
        )

        source = "Gemini classification"

        print(
            "Gemini classification successful",
            flush=True
        )

    row = next(

        (
            x for x in GRID
            if x["id"] == chosen
        ),

        None
    )

    return {

        "section": (

            f"Substation {row['station']} "
            f"/ Feeder {row['id'][1:]}"

            if row

            else "Unresolved — review required"
        ),

        "confidence": (

            "High match"

            if row and match and station

            else "Moderate match"

            if row

            else "Insufficient evidence"
        ),

        "source": source,

        "steps": [

            "Record the reported symptoms "
            "in the simulated incident log.",

            "Review the displayed fictional "
            "alarm and reading records.",

            "Request an authorized engineer "
            "review in the training workflow.",

            "Record the review request and "
            "prepare shift handover. "
            "No equipment action is performed."
        ]
    }


# ==========================================
# Original standalone server compatibility
# ==========================================


class Handler(SimpleHTTPRequestHandler):

    def do_GET(self):

        if self.path == "/api/grid":

            self.send_json(200, GRID)

        elif self.path in (
            "/", "/index.html"
        ):

            self.path = "/index.html"

            super().do_GET()

        else:

            self.send_error(404)

    def send_json(self, status, obj):

        body = json.dumps(obj).encode()

        self.send_response(status)

        self.send_header(
            "Content-Type",
            "application/json"
        )

        self.send_header(
            "Content-Length",
            str(len(body))
        )

        self.end_headers()

        self.wfile.write(body)

    def do_POST(self):

        if self.path != "/api/analyze":

            return self.send_error(404)

        try:

            length = int(
                self.headers.get(
                    "Content-Length",
                    "0"
                )
            )

            if not 0 < length <= 10000:

                raise ValueError(
                    "Invalid request size"
                )

            report = json.loads(
                self.rfile.read(length)
            )["report"]

            if (
                not isinstance(report, str)
                or not 0 < len(report.strip()) <= 2000
            ):

                raise ValueError(
                    "Invalid fault report"
                )

            self.send_json(
                200,
                analyze(report)
            )

        except Exception as error:

            print(
                "Classification error:",
                type(error).__name__,
                flush=True
            )

            self.send_json(

                400,

                {
                    "error":
                        "Analysis failed. "
                        "Check the terminal for details."
                }
            )


if __name__ == "__main__":

    print(
        "GridPulse: http://localhost:8000"
    )

    ThreadingHTTPServer(

        ("127.0.0.1", 8000),

        Handler

    ).serve_forever()
