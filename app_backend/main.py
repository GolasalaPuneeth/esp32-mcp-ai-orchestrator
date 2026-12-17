from fastmcp import FastMCP
from fastmcp.server.transforms import ResourcesAsTools
from fastmcp.server.lifespan import lifespan
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from DatabaseLayer import engine, SQLModel
from ServiceLayer import Itool,Tool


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

app_obj: Itool = Tool()

mcp.http_app(middleware=middleware)

mcp.add_tool(app_obj.light_control)
mcp.add_tool(app_obj.send_html_email)
mcp.add_tool(app_obj.light_blink)
mcp.add_resource(app_obj.light_status)
mcp.add_resource(app_obj.on_off_metrics)
mcp.add_resource(app_obj.user_list)

mcp.add_transform(ResourcesAsTools(mcp))


if __name__ == "__main__":
    mcp.run(transport="http", host="0.0.0.0", port=8003)