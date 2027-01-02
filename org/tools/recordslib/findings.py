"""A finding: one defect in the records, with a stable rule id (S0/WP2a R17)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Finding:
    """`<rule-id> <path>[:<line>]: <message>`; the path is relative to the repository root, with `/`."""

    rule: str
    path: str
    line: int | None
    message: str
    warning: bool = False  # a clock rule's finding (S0/WP24-R5): printed and counted, never a reason to exit non-zero

    def format(self) -> str:
        where = self.path if self.line is None else f"{self.path}:{self.line}"
        text = " ".join(str(self.message).split())
        return f"{'warning ' if self.warning else ''}{self.rule} {where}: {text}"

    def sort_key(self) -> tuple[str, int]:
        return (self.path, self.line or 0)
