import sys
from pathlib import Path

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


@pytest.mark.asyncio
async def test_filesystem_server_exposes_tools_over_stdio() -> None:
    project_root = Path(__file__).resolve().parents[1]
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "intel_mcp_servers.filesystem"],
        env={"MCP_FS_ROOTS": str(project_root)},
    )

    async with stdio_client(params) as (read, write), ClientSession(read, write) as session:
        await session.initialize()
        tools = await session.list_tools()
        names = {tool.name for tool in tools.tools}

    assert {"list_roots", "read_file", "write_file", "search_files"} <= names
