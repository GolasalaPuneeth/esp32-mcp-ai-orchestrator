from sqlmodel import Field, SQLModel
from typing import Optional
import random
from datetime import datetime,timezone

USERS = ("USER_1", "USER_2", "USER_3", "USER_4", "USER_5")

class LightLog(SQLModel, table=True):
    __tablename__ = "light_log"

    id: Optional[int] = Field(default=None, primary_key=True)
    person: str = Field(default_factory=lambda: random.choice(USERS), index=True)
    light_status: Optional[str] = None
    blinked_for: Optional[int] = Field(default=None, description="Blink duration in seconds")
    date_time: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())