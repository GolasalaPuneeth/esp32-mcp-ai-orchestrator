from .models import Hero
from .db import async_session_maker
from sqlmodel import select
from typing import Optional
from fastmcp.tools import tool
# from fastmcp.resources import resource

@tool()
async def create_hero(name: str, age: int, secret_name: str) -> dict:
    """Create a new hero in the database."""
    async with async_session_maker() as session:
        hero = Hero(name=name, age=age, secret_name=secret_name)
        session.add(hero)
        await session.commit()
        await session.refresh(hero)
        return hero.model_dump()


@tool()
async def list_heroes() -> list[dict]:
    """List all heroes in the database."""
    async with async_session_maker() as session:
        result = await session.exec(select(Hero))
        heroes = result.all()
        return [h.model_dump() for h in heroes]


tool()
async def get_hero(hero_id: int) -> dict:
    """Get a single hero by ID."""
    async with async_session_maker() as session:
        hero = await session.get(Hero, hero_id)
        if hero is None:
            raise ValueError(f"Hero with id {hero_id} not found")
        return hero.model_dump()


tool()
async def update_hero(
    hero_id: int,
    name: Optional[str] = None,
    age: Optional[int] = None,
    secret_name: Optional[str] = None,
) -> dict:
    """Update an existing hero's fields. Only provided fields are updated."""
    async with async_session_maker() as session:
        hero = await session.get(Hero, hero_id)
        if hero is None:
            raise ValueError(f"Hero with id {hero_id} not found")

        if name is not None:
            hero.name = name
        if age is not None:
            hero.age = age
        if secret_name is not None:
            hero.secret_name = secret_name

        session.add(hero)
        await session.commit()
        await session.refresh(hero)
        return hero.model_dump()


tool()
async def delete_hero(hero_id: int) -> dict:
    """Delete a hero by ID."""
    async with async_session_maker() as session:
        hero = await session.get(Hero, hero_id)
        if hero is None:
            raise ValueError(f"Hero with id {hero_id} not found")

        await session.delete(hero)
        await session.commit()
        return {"deleted": hero_id, "status": "success"}
