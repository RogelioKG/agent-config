"""The MCP tools, one per module: signature (parameters), docstring (description), implementation.

Adding a tool: write a module with one function, then import it and list it in TOOLS.
"""

from .append import append
from .locate import locate
from .tree import tree

TOOLS = [tree, locate, append]
