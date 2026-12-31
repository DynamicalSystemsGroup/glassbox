"""The one error that means the tool could not run (exit 2), as opposed to a finding about the records (exit 1)."""


class ToolError(Exception):
    """Unreadable data, bad arguments or a broken rule module: `check` exits 2 with the message on standard error."""
