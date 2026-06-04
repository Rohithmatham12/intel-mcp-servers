from __future__ import annotations

import asyncio
import os
import re
from collections.abc import Sequence
from typing import Any

import asyncpg
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

from intel_mcp_servers.config import env_bool, env_int

READ_ONLY_RE = re.compile(r"^\s*(select|with|show|explain)\b", re.IGNORECASE | re.DOTALL)
MUTATING_RE = re.compile(
    r"\b(insert|update|delete|drop|alter|create|truncate|grant|revoke|merge|call|copy)\b",
    re.IGNORECASE,
)

mcp = FastMCP("postgresql-mcp")


def is_read_only_sql(sql: str) -> bool:
    stripped = sql.strip().rstrip(";")
    if not stripped:
        return False
    return bool(READ_ONLY_RE.match(stripped)) and not bool(MUTATING_RE.search(stripped))


def _database_url() -> str:
    value = os.getenv("DATABASE_URL") or os.getenv("POSTGRES_DSN")
    if not value:
        raise RuntimeError("Set DATABASE_URL or POSTGRES_DSN before starting mcp-postgres.")
    return value


async def _fetch(sql: str, *args: Any) -> list[dict[str, Any]]:
    timeout_ms = env_int("POSTGRES_STATEMENT_TIMEOUT_MS", 5000)
    conn = await asyncpg.connect(_database_url(), command_timeout=timeout_ms / 1000)
    try:
        await conn.execute(f"SET statement_timeout = {timeout_ms}")
        rows = await conn.fetch(sql, *args)
        return [dict(row) for row in rows]
    finally:
        await conn.close()


def _limit_sql(sql: str, max_rows: int) -> str:
    cleaned = sql.strip().rstrip(";")
    if re.search(r"\blimit\s+\d+\b", cleaned, re.IGNORECASE):
        return cleaned
    return f"SELECT * FROM ({cleaned}) AS mcp_limited_query LIMIT {max_rows}"


async def run_query(sql: str, params: Sequence[Any] | None = None) -> list[dict[str, Any]]:
    allow_writes = env_bool("POSTGRES_ALLOW_WRITES", False)
    if not allow_writes and not is_read_only_sql(sql):
        raise ValueError("Only read-only SQL is allowed unless POSTGRES_ALLOW_WRITES=true.")

    max_rows = env_int("POSTGRES_MAX_ROWS", 100)
    bounded_sql = sql if allow_writes else _limit_sql(sql, max_rows)
    return await _fetch(bounded_sql, *(params or []))


@mcp.tool()
async def list_schemas() -> list[dict[str, Any]]:
    """List non-system PostgreSQL schemas."""
    return await _fetch(
        """
        SELECT schema_name
        FROM information_schema.schemata
        WHERE schema_name NOT LIKE 'pg_%'
          AND schema_name <> 'information_schema'
        ORDER BY schema_name
        """
    )


@mcp.tool()
async def list_tables(schema: str = "public") -> list[dict[str, Any]]:
    """List tables and views in a schema."""
    return await _fetch(
        """
        SELECT table_schema, table_name, table_type
        FROM information_schema.tables
        WHERE table_schema = $1
        ORDER BY table_name
        """,
        schema,
    )


@mcp.tool()
async def describe_table(table: str, schema: str = "public") -> list[dict[str, Any]]:
    """Describe columns for a table."""
    return await _fetch(
        """
        SELECT column_name, data_type, is_nullable, column_default
        FROM information_schema.columns
        WHERE table_schema = $1 AND table_name = $2
        ORDER BY ordinal_position
        """,
        schema,
        table,
    )


@mcp.tool()
async def query(sql: str, params: list[Any] | None = None) -> list[dict[str, Any]]:
    """Run a bounded SQL query. Read-only by default."""
    return await run_query(sql, params)


def main() -> None:
    load_dotenv()
    mcp.run()


if __name__ == "__main__":
    asyncio.run(asyncio.to_thread(main))
