from __future__ import annotations

import datetime as dt

from pydantic import BaseModel, Field


class LineItem(BaseModel):
    description: str = Field(min_length=1)
    quantity: float = Field(gt=0, default=1)
    unit_price: float | None = Field(default=None, ge=0)
    amount: float = Field(ge=0, description="quantity x unit price, as printed")


class Receipt(BaseModel):
    """A shop receipt or simple invoice."""

    merchant: str = Field(min_length=1)
    date: dt.date | None = Field(default=None, description="ISO 8601 date")
    currency: str = Field(pattern=r"^[A-Z]{3}$", description="ISO 4217 code, e.g. EUR")
    items: list[LineItem] = Field(default_factory=list)
    tax: float | None = Field(default=None, ge=0)
    total: float = Field(ge=0)

    def rules(self) -> list[str]:
        errors = []
        if self.items:
            subtotal = sum(i.amount for i in self.items) + (self.tax or 0)
            if abs(subtotal - self.total) > max(0.02, 0.01 * self.total):
                errors.append(
                    f"items + tax = {subtotal:.2f} does not match total = {self.total:.2f}"
                )
        for i, item in enumerate(self.items):
            if (
                item.unit_price is not None
                and abs(item.quantity * item.unit_price - item.amount) > 0.02
            ):
                errors.append(f"item {i}: quantity x unit_price != amount")
        if self.date and self.date > dt.date.today():
            errors.append("date is in the future")
        return errors
