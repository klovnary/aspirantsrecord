"""Only this PC's own pages may talk to the app's local server.

The server listens on 127.0.0.1 only, so nothing on the internet or your network can reach it.
What's left is a web page open in your browser trying to call it in the background. This guard
refuses any request (and the live connection the windows use) that:
- names a host other than 127.0.0.1 / localhost on our port (blocks DNS-rebinding tricks), or
- comes from another website (its Origin header isn't our own address).
OBS Browser Sources and the app's own windows load from our address, so they pass.
"""
from __future__ import annotations


class LocalOnly:
    def __init__(self, app, port: int):
        self.app = app
        self.hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}
        self.origins = {f"http://{h}" for h in self.hosts}

    async def __call__(self, scope, receive, send):
        if scope["type"] in ("http", "websocket"):
            headers = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope.get("headers", [])}
            host = headers.get("host", "")
            origin = headers.get("origin")
            if host not in self.hosts or (origin is not None and origin not in self.origins):
                if scope["type"] == "websocket":
                    await send({"type": "websocket.close", "code": 1008})
                else:
                    await send({"type": "http.response.start", "status": 403,
                                "headers": [(b"content-type", b"text/plain")]})
                    await send({"type": "http.response.body", "body": b"Forbidden"})
                return
        await self.app(scope, receive, send)
