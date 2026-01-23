from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class TermBase(BaseModel):
    term: str
    description: str
    category: str = "Общий"

class TermCreate(TermBase):
    pass

class TermUpdate(BaseModel):
    term: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None

class TermResponse(TermBase):
    id: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True