
"""
GridPulse deployment security.

Local development remains unchanged.
Hosted demos require authentication.
"""

import asyncio
import base64
import binascii
import hmac
import os

from dotenv import load_dotenv
from starlette.datastructures import Headers
from starlette.responses import PlainTextResponse


load_dotenv()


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

            await response(scope, receive, send)
            return

        # Require valid credentials for both
        # HTTP requests and WebSocket connections.
        if not valid_credentials(headers):

            if scope_type == "websocket":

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

        # Restrict hosted WebSocket origins.
        if scope_type == "websocket":

            if not is_allowed_origin(
                headers.get("origin")
            ):

                await send({
                    "type": "websocket.close",
                    "code": 1008
                })

                return

            if (
                self.active_live_sessions
                >= self.max_live_sessions
            ):

                await send({
                    "type": "websocket.close",
                    "code": 1013
                })

                return

            self.active_live_sessions += 1

            try:

                await asyncio.wait_for(
                    self.app(
                        scope, receive, send
                    ),
                    timeout=self.max_session_seconds
                )

            except asyncio.TimeoutError:
                # Cancellation ends the ASGI handler.
                pass

            finally:

                self.active_live_sessions -= 1

            return

        # Reject browser state-changing requests
        # from unexpected websites.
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

        await self.app(scope, receive, send)
