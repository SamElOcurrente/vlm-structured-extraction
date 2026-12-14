from __future__ import annotations

from pydantic import BaseModel, Field


class Table(BaseModel):
    """Any table: a header and rows of cells, as text."""

    title: str | None = None
    header: list[str] = Field(min_length=1)
    rows: list[list[str]]

    def rules(self) -> list[str]:
        n = len(self.header)
        return [
            f"row {i} has {len(r)} cells, header has {n}"
            for i, r in enumerate(self.rows)
            if len(r) != n
        ]
