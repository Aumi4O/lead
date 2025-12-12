from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, EmailStr, Field


class OptInRequest(BaseModel):
    name: str = Field(..., min_length=2)
    email: EmailStr
    brand_focus: Optional[str] = None
    categories: List[str] = Field(default_factory=list)
    budget: Optional[str] = None
    preferences: Optional[str] = None


class Offer(BaseModel):
    title: str
    description: str
    price_hint: Optional[str] = None
    media_url: Optional[str] = None


class OptInResponse(BaseModel):
    id: int
    created_at: datetime
    status: str
    offers: List[Offer]


