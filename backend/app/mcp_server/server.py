"""
Standalone Python MCP server exposing the `weather_lookup` tool.

Run directly for local development/testing:
    python -m app.mcp_server.server

The FastAPI backend talks to this server as an MCP client over stdio (see
app/mcp_client.py). Keeping this as a separate process is what lets the LLM
"call a tool" rather than the backend just calling a Python function
directly — it's the real MCP boundary described in the project spec, and it
means the tool could later be moved to run on a different machine/language
with zero change to the LLM-facing contract.
"""
from __future__ import annotations

import asyncio
import logging

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import TextContent, Tool

from app.mcp_server.tools import WEATHER_LOOKUP_TOOL_SCHEMA, weather_lookup

logger = logging.getLogger("wopr.mcp_server")

app = Server("wopr-weather")


@app.list_tools()
async def list_tools() -> list[Tool]:
    schema = WEATHER_LOOKUP_TOOL_SCHEMA
    return [
        Tool(
            name=schema["name"],
            description=schema["description"],
            inputSchema=schema["inputSchema"],
        )
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    if name != "weather_lookup":
        raise ValueError(f"Unknown tool: {name}")

    result = await weather_lookup(
        location=arguments["location"],
        date=arguments.get("date"),
        forecast_type=arguments.get("forecast_type", "daily"),
    )
    import json

    return [TextContent(type="text", text=json.dumps(result))]


async def main() -> None:
    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(main())
