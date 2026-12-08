from sqlmodel import Field, SQLModel
from typing import Optional

class Hero(SQLModel, table=True):
    __tablename__ = "light_log"

    id: Optional[int] = Field(default=None, primary_key=True)
    person: str = Field(index=True)
    light_status: Optional[int] = None
    blinked_for: Optional[int] = Field(default=None, description="Blink duration in seconds")
    date_time: str