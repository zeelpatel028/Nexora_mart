from typing import Optional
from pydantic import BaseModel, Field


class GroceryEmployeeCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    phone: Optional[str] = None
    role: str = "Cashier"
    salary: float = Field(0.0, ge=0)
