"""MCP protocol layer: the server instance, tool registration, and the entry point."""

import functools

from mcp.server.mcpserver import MCPServer
from mcp.types import CallToolResult, TextContent

from . import __version__
from .errors import ToolError
from .tools import TOOLS

app = MCPServer("notionkit", version=__version__, log_level="WARNING")


def _as_result(fn):
    @functools.wraps(fn)
    def call(*args, **kwargs):
        try:
            text, is_error = fn(*args, **kwargs), False
        except (ToolError, ValueError, TypeError) as e:
            text, is_error = f"Error: {e}", True
        except Exception as e:  # never leak a traceback or an unexpected message
            text, is_error = f"Error: {type(e).__name__}", True
        return CallToolResult(content=[TextContent(type="text", text=text)], is_error=is_error)

    return call


for _fn in TOOLS:
    app.add_tool(_as_result(_fn), name=f"notion-{_fn.__name__}", description=" ".join(_fn.__doc__.split()), structured_output=False)


def main():
    app.run()


if __name__ == "__main__":
    main()
