import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from server import mcp  # noqa: E402

_mcp_app = mcp.http_app(path="/mcp", stateless_http=True, json_response=True)


class _PathToMcp:
    """Route every HTTP request to the MCP endpoint, whatever path the
    serverless platform delivers the request on."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http" and scope["path"] != "/mcp":
            scope = dict(scope)
            scope["path"] = "/mcp"
            scope["raw_path"] = b"/mcp"
        await self.app(scope, receive, send)


app = _PathToMcp(_mcp_app)
