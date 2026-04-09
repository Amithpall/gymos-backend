"""Staff request schemas."""
from pydantic import BaseModel
from datetime import datetime
from typing import Optional


class StaffRequestResponse(BaseModel):
    id: int
    gym_code: str
    user_id: int
    role: str
    status: str
    requested_at: datetime
    resolved_at: Optional[datetime] = None
    resolved_by: Optional[int] = None
    user_email: Optional[str] = None
    user_name: Optional[str] = None

    model_config = {"from_attributes": True}
