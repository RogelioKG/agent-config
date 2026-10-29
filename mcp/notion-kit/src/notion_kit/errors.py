"""Errors whose message is reported to the caller as the tool result."""


class ToolError(Exception):
    """An expected failure; its message is safe to show and never contains the token."""


class ParseError(ToolError):
    """A Notion-flavored Markdown file that cannot be parsed."""

    def __init__(self, line, msg):
        super().__init__(f"line {line}: {msg}")
        self.line, self.msg = line, msg


class AppendError(ToolError):
    """Blocks that cannot be written as planned."""
