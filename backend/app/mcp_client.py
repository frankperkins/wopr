"""
Thin MCP client wrapper. Spawns app/mcp_server/server.py as a subprocess and
talks to it over stdio using the Python MCP SDK, so the agent pipeline goes
through the real MCP protocol (JSON-RPC over stdio) rather than an in-process
function call — matching the architecture in the spec (LLM -> MCP Client ->
MCP Server -> Weather API).
"""
from __future__ import annotations

import json
import sys
from contextlib import asynccontextmanager

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


@asynccontextmanager
async def mcp_session():
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "app.mcp_server.server"],
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            yield session


async def call_weather_lookup(location: str, date: str | None = None, forecast_type: str = "daily") -> dict:
    arguments = {"location": location, "forecast_type": forecast_type}
    if date:
        arguments["date"] = date

    async with mcp_session() as session:
        result = await session.call_tool("weather_lookup", arguments=arguments)
        text = result.content[0].text if result.content else "{}"
        return json.loads(text)
