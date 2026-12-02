
"""
GridPulse deployment security.

Local development remains unchanged.
Hosted demos use Basic authentication
and signed session cookies.
"""

import asyncio
import base64
import binascii
import hashlib
import hmac
import os
import secrets
import time

from http.cookies import SimpleCookie, CookieError

from dotenv import load_dotenv
from starlette.datastructures import Headers, MutableHeaders
from starlette.responses import PlainTextResponse


load_dotenv()

COOKIE_NAME = "gridpulse_session"
SESSION_TTL = 8 * 60 * 60


def is_hosted():

    return (
        os.getenv("RENDER", "").lower() == "true"
        or os.getenv(
            "GRIDPULSE_REQUIRE_AUTH", ""
        ).lower() == "true"
    )


def allowed_origins():

    origins = {
        "http://localhost:8000",
        "http://127.0.0.1:8000"
    }

    render_url = os.getenv(
        "RENDER_EXTERNAL_URL", ""
    ).strip().rstrip("/")

    if render_url:
        origins.add(render_url)

    extra_origins = os.getenv(
        "GRIDPULSE_ALLOWED_ORIGINS", ""
    )

    for origin in extra_origins.split(","):

        origin = origin.strip().rstrip("/")

        if origin:
            origins.add(origin)

    return origins


def is_allowed_origin(origin):

    return origin in allowed_origins()


def valid_credentials(headers):

    username = os.getenv(
        "GRIDPULSE_DEMO_USER", ""
    )

    password = os.getenv(
        "GRIDPULSE_DEMO_PASSWORD", ""
    )

    if not username or not password:
        return False

    authorization = headers.get(
        "authorization", ""
    )

    try:

        scheme, encoded = authorization.split(
            " ", 1
        )

        if scheme.lower() != "basic":
            return False

        decoded = base64.b64decode(
            encoded,
            validate=True
        ).decode("utf-8")

        provided_user, provided_password = (
            decoded.split(":", 1)
        )

    except (
        ValueError,
        UnicodeError,
        binascii.Error
    ):
        return False

    user_matches = hmac.compare_digest(
        provided_user.encode("utf-8"),
        username.encode("utf-8")
    )

    password_matches = hmac.compare_digest(
        provided_password.encode("utf-8"),
        password.encode("utf-8")
    )

    return user_matches and password_matches


# ==========================================
# Signed session cookie authentication
# ==========================================


def session_secret():

    username = os.getenv(
        "GRIDPULSE_DEMO_USER", ""
    )

    password = os.getenv(
        "GRIDPULSE_DEMO_PASSWORD", ""
    )

    if not username or not password:
        return None

    return hashlib.sha256(
        (
            "GridPulse-session-v1:"
            + username
            + ":"
            + password
        ).encode("utf-8")
    ).digest()


def create_session_token():

    secret = session_secret()

    if secret is None:
        return None

    expiry = int(time.time()) + SESSION_TTL

    nonce = secrets.token_hex(16)

    payload = f"{expiry}.{nonce}"

    signature = hmac.new(
        secret,
        payload.encode("utf-8"),
        hashlib.sha256
    ).hexdigest()

    return f"{payload}.{signature}"


def valid_session_cookie(headers):

    secret = session_secret()

    if secret is None:
        return False

    try:

        cookies = SimpleCookie()

        cookies.load(
            headers.get("cookie", "")
        )

        item = cookies.get(COOKIE_NAME)

        if item is None:
            return False

        token = item.value

        expiry, nonce, signature = token.split(
            ".", 2
        )

        expires_at = int(expiry)

        if expires_at <= int(time.time()):
            return False

        payload = f"{expiry}.{nonce}"

        expected_signature = hmac.new(
            secret,
            payload.encode("utf-8"),
            hashlib.sha256
        ).hexdigest()

        return hmac.compare_digest(
            signature.encode("utf-8"),
            expected_signature.encode("utf-8")
        )

    except (
        ValueError,
        TypeError,
        CookieError,
        UnicodeError
    ):
        return False


def build_session_cookie(scope):

    token = create_session_token()

    if token is None:
        return None

    cookie = SimpleCookie()

    cookie[COOKIE_NAME] = token

    cookie[COOKIE_NAME]["path"] = "/"

    cookie[COOKIE_NAME]["httponly"] = True

    cookie[COOKIE_NAME]["samesite"] = "Strict"

    cookie[COOKIE_NAME]["max-age"] = SESSION_TTL

    # Secure cookies in the hosted HTTPS environment.
    secure = (
        scope.get("scheme") == "https"
        or os.getenv(
            "RENDER", ""
        ).lower() == "true"
        or os.getenv(
            "RENDER_EXTERNAL_URL", ""
        ).startswith("https://")
    )

    if secure:
        cookie[COOKIE_NAME]["secure"] = True

    return cookie.output(header="").strip()


# ==========================================
# Deployment security middleware
# ==========================================


class DeploymentSecurityMiddleware:

    def __init__(self, app):

        self.app = app
        self.active_live_sessions = 0
        self.max_live_sessions = 2
        self.max_session_seconds = 600

    async def __call__(
        self, scope, receive, send
    ):

        scope_type = scope["type"]

        if scope_type not in (
            "http", "websocket"
        ):

            await self.app(scope, receive, send)
            return

        # Preserve the existing local workflow.
        if not is_hosted():

            await self.app(scope, receive, send)
            return

        headers = Headers(scope=scope)

        path = scope.get("path", "")

        method = scope.get("method", "GET")

        # Public health check for Render.
        if (
            scope_type == "http"
            and path == "/healthz"
            and method in ("GET", "HEAD")
        ):

            response = PlainTextResponse("OK")

            await response(
                scope, receive, send
            )

            return

        basic_authenticated = valid_credentials(
            headers
        )

        cookie_authenticated = valid_session_cookie(
            headers
        )

        authenticated = (
            basic_authenticated
            or cookie_authenticated
        )

        # Block unauthorized requests.
        if not authenticated:

            if scope_type == "websocket":

                print(
                    "WebSocket rejected: "
                    "authentication missing or invalid",
                    flush=True
                )

                await send({
                    "type": "websocket.close",
                    "code": 1008
                })

            else:

                response = PlainTextResponse(
                    "GridPulse reviewer login required.",
                    status_code=401,
                    headers={
                        "WWW-Authenticate":
                            'Basic realm="GridPulse Demo"',
                        "Cache-Control": "no-store"
                    }
                )

                await response(
                    scope, receive, send
                )

            return

        # Hosted WebSocket security.
        if scope_type == "websocket":

            origin = headers.get("origin")

            if not is_allowed_origin(origin):

                print(
                    "WebSocket rejected: "
                    "origin not allowed",
                    flush=True
                )

                await send({
                    "type": "websocket.close",
                    "code": 1008
                })

                return

            if (
                self.active_live_sessions
                >= self.max_live_sessions
            ):

                print(
                    "WebSocket rejected: "
                    "session limit reached",
                    flush=True
                )

                await send({
                    "type": "websocket.close",
                    "code": 1013
                })

                return

            self.active_live_sessions += 1

            print(
                "WebSocket authentication successful",
                flush=True
            )

            try:

                await asyncio.wait_for(
                    self.app(
                        scope, receive, send
                    ),
                    timeout=self.max_session_seconds
                )

            except asyncio.TimeoutError:

                print(
                    "Live session time limit reached",
                    flush=True
                )

            finally:

                self.active_live_sessions -= 1

            return

        # Protect state-changing HTTP requests.
        if method not in (
            "GET", "HEAD", "OPTIONS"
        ):

            if not is_allowed_origin(
                headers.get("origin")
            ):

                response = PlainTextResponse(
                    "Origin not allowed.",
                    status_code=403
                )

                await response(
                    scope, receive, send
                )

                return

        # Issue a signed cookie after successful
        # Basic authentication.
        issue_cookie = (
            basic_authenticated
            and not cookie_authenticated
        )

        async def send_with_cookie(message):

            if (
                message["type"]
                == "http.response.start"
            ):

                response_headers = MutableHeaders(
                    scope=message
                )

                response_headers[
                    "Cache-Control"
                ] = "no-store"

                if issue_cookie:

                    cookie = build_session_cookie(
                        scope
                    )

                    if cookie:

                        response_headers.append(
                            "set-cookie",
                            cookie
                        )

            await send(message)

        await self.app(
            scope,
            receive,
            send_with_cookie
        )
