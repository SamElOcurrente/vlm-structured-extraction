from pydantic import BaseModel

from .receipt import Receipt
from .table import Table

SCHEMAS: dict[str, type[BaseModel]] = {"receipt": Receipt, "table": Table}
