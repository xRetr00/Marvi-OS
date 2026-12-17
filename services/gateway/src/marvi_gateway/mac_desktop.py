"""Private, desktop-owned Chat listener. Never adopt another process's port."""

import hmac
import os
import socket

import uvicorn
from starlette.requests import Request
from starlette.responses import JSONResponse

from . import localauth


def main() -> None:
    os.umask(0o077)
    token = os.environ["MARVI_LOCAL_TOKEN"]
    if not token or int(os.environ["MARVI_PARENT_PID"]) != os.getppid():
        raise RuntimeError("Missing desktop owner")
    os.environ["MARVI_DESKTOP_CHAT"] = "1"
    from .app import app

    async def private(scope, receive, send):
        if scope["type"] == "http":
            request = Request(scope)
            offered = request.headers.get(localauth.HEADER, "")
            path = scope["path"]
            if localauth.from_a_browser(request) or not hmac.compare_digest(
                offered.encode(), token.encode()
            ):
                return await JSONResponse({"detail": "Forbidden"}, 403)(scope, receive, send)
            if not (
                path in {"/health", "/runtime", "/models", "/providers", "/chat"}
                or path in {"/speech/read-aloud", "/speech/render", "/speech/stop"}
                or path.startswith(("/chat/", "/providers/"))
            ):
                return await JSONResponse({"detail": "Unavailable on macOS"}, 404)(
                    scope, receive, send
                )
        await app(scope, receive, send)

    with socket.create_server(("127.0.0.1", 0)) as listener:
        config = uvicorn.Config(
            private, access_log=False, ws="none", timeout_graceful_shutdown=2
        )
        print(f"MARVI_PORT={listener.getsockname()[1]}", flush=True)
        uvicorn.Server(config).run(sockets=[listener])


if __name__ == "__main__":
    main()
