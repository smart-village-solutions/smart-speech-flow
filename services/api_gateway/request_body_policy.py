"""Bound HTTP bodies before JSON decoding or multipart spooling."""

from starlette.datastructures import Headers
from starlette.middleware.body_limit import RequestBodyLimitMiddleware
from starlette.types import ASGIApp, Receive, Scope, Send

from .audio_processing import AudioSpecs

MAX_SESSION_BODY_BYTES = 64 * 1024
MAX_AUDIO_FILE_BYTES = int(AudioSpecs.MAX_FILE_SIZE_MB * 1024 * 1024)
MAX_AUDIO_BODY_BYTES = MAX_AUDIO_FILE_BYTES + 1024 * 1024
# Recording recovery accepts batches of up to 2,000 sealed keys.
MAX_OTHER_BODY_BYTES = 4 * 1024 * 1024

_SESSION_PREFIXES = ("/api/admin/session/", "/api/customer/session/")


class GatewayRequestBodyLimit:
    """Apply the smaller session limit even on the routes that also accept audio."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app
        self.session = RequestBodyLimitMiddleware(app, MAX_SESSION_BODY_BYTES)
        self.audio = RequestBodyLimitMiddleware(app, MAX_AUDIO_BODY_BYTES)
        self.other = RequestBodyLimitMiddleware(app, MAX_OTHER_BODY_BYTES)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope["path"].removeprefix(scope.get("root_path", ""))
        if not path.startswith(_SESSION_PREFIXES):
            await self.other(scope, receive, send)
            return

        content_type = Headers(scope=scope).get("content-type", "")
        if (
            scope["method"] == "POST"
            and path.endswith("/message")
            and content_type.partition(";")[0].strip().lower() == "multipart/form-data"
        ):
            await self.audio(scope, receive, send)
            return

        await self.session(scope, receive, send)
