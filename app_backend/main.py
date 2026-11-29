from fastmcp import FastMCP
from fastmcp.server.lifespan import lifespan
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from DatabaseLayer import engine,SQLModel,create_hero,delete_hero,get_hero
# from sqlmodel import SQLModel, Field, select
# from sqlmodel.ext.asyncio.session import AsyncSession
# from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

# DATABASE_URL = "sqlite+aiosqlite:///./heroes.db"

# engine = create_async_engine(DATABASE_URL, echo=False)
# async_session_maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


@lifespan
async def db_lifespan(server: FastMCP):  # <-- Add the 'server' parameter
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    yield
    await engine.dispose()

mcp = FastMCP("My MCP Server",lifespan=db_lifespan)

middleware = [
    Middleware(
        CORSMiddleware,
        allow_origins=["*"],  # Allow all origins; use specific origins for security
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=[
            "mcp-protocol-version",
            "mcp-session-id",
            "Authorization",
            "Content-Type",
        ],
        expose_headers=["mcp-session-id"],
    )
]
mcp.http_app(middleware=middleware)

mcp.add_tool(create_hero)
mcp.add_tool(delete_hero)
mcp.add_tool(get_hero)


if __name__ == "__main__":
    mcp.run(transport="http", host="0.0.0.0", port=8003)