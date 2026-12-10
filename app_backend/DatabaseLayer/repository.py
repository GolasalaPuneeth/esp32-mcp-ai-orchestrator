from .models import LightLog
from .db import async_session_maker
from sqlmodel import select
from typing import Optional
from fastmcp.tools import tool
import datetime

async def create_log(light_status:str) -> dict:
    async with async_session_maker() as session:
        light_log: LightLog = LightLog(light_status=light_status)
        session.add(light_log)
        await session.commit()
        await session.refresh(light_log)
        return True


async def list_of_logs(
    from_time: Optional[datetime.datetime | str] = None,
    to_time: Optional[datetime.datetime | str] = None,
) -> list[dict]:
    """List logs in the database, optionally filtered between from_time and to_time."""
    from_str = (
        from_time.isoformat()
        if isinstance(from_time, datetime.datetime)
        else from_time
    )
    to_str = (
        to_time.isoformat()
        if isinstance(to_time, datetime.datetime)
        else to_time
    )

    async with async_session_maker() as session:
        stmt = select(LightLog)

        if from_str is not None:
            stmt = stmt.where(LightLog.date_time >= from_str)
        if to_str is not None:
            stmt = stmt.where(LightLog.date_time <= to_str)

        result = await session.exec(stmt)
        logs = result.all()
        return [l.model_dump() for l in logs]

async def list_by_user(user_name:str): 
    async with async_session_maker() as session:
        stmt = select(LightLog).where(LightLog.person == user_name)
        result = await session.exec(stmt)
        user_logs = result.all()
        if not user_logs:
            return "user not found"
        return [l.model_dump() for l in user_logs]

# async def get_hero(hero_id: int) -> dict:
#     """Get a single hero by ID."""
#     async with async_session_maker() as session:
#         hero = await session.get(Hero, hero_id)
#         if hero is None:
#             raise ValueError(f"Hero with id {hero_id} not found")
#         return hero.model_dump()


# tool()
# async def update_hero(
#     hero_id: int,
#     name: Optional[str] = None,
#     age: Optional[int] = None,
#     secret_name: Optional[str] = None,
# ) -> dict:
#     """Update an existing hero's fields. Only provided fields are updated."""
#     async with async_session_maker() as session:
#         hero = await session.get(Hero, hero_id)
#         if hero is None:
#             raise ValueError(f"Hero with id {hero_id} not found")

#         if name is not None:
#             hero.name = name
#         if age is not None:
#             hero.age = age
#         if secret_name is not None:
#             hero.secret_name = secret_name

#         session.add(hero)
#         await session.commit()
#         await session.refresh(hero)
#         return hero.model_dump()


# tool()
# async def delete_hero(hero_id: int) -> dict:
#     """Delete a hero by ID."""
#     async with async_session_maker() as session:
#         hero = await session.get(Hero, hero_id)
#         if hero is None:
#             raise ValueError(f"Hero with id {hero_id} not found")

#         await session.delete(hero)
#         await session.commit()
#         return {"deleted": hero_id, "status": "success"}
