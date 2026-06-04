# Intel MCP Servers

Three production-minded Model Context Protocol servers built with the official Python MCP SDK:

- **PostgreSQL MCP server**: inspect schemas/tables and run bounded read-only SQL queries.
- **REST adapter MCP server**: expose allowlisted HTTP APIs as MCP tools.
- **Filesystem MCP server**: safely list, read, write, search, and inspect files inside configured roots.

The implementation favors interviewer-friendly defaults: explicit configuration, path containment, REST host allowlists, bounded query output, and tests for the safety boundaries.

## Quick Start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
```

## Servers

### PostgreSQL

Set a connection string and start the server:

```bash
export DATABASE_URL="postgresql://postgres:postgres@localhost:5432/app"
mcp-postgres
```

Optional settings:

```bash
export POSTGRES_MAX_ROWS=100
export POSTGRES_STATEMENT_TIMEOUT_MS=5000
export POSTGRES_ALLOW_WRITES=false
```

Available tools include:

- `list_schemas`
- `list_tables`
- `describe_table`
- `query`

By default, `query` accepts read-only SQL only. Set `POSTGRES_ALLOW_WRITES=true` for controlled local demos.

### REST Adapter

Point the adapter at an allowlist config:

```bash
export REST_ADAPTER_CONFIG=examples/rest-adapter.config.json
mcp-rest-adapter
```

The config maps stable endpoint names to base URLs, allowed methods, optional default headers, and timeout settings. The exposed `request` tool only talks to configured endpoint names.

### Filesystem

Pin the server to one or more root directories:

```bash
export MCP_FS_ROOTS="$PWD"
mcp-filesystem
```

Available tools include:

- `list_directory`
- `read_file`
- `write_file`
- `search_files`
- `stat_path`

All paths are resolved under configured roots. Attempts to escape with `..`, symlinks, or absolute paths outside the roots are rejected.

## Claude Desktop / MCP Client Example

```json
{
  "mcpServers": {
    "postgres": {
      "command": "mcp-postgres",
      "env": {
        "DATABASE_URL": "postgresql://postgres:postgres@localhost:5432/app"
      }
    },
    "rest-adapter": {
      "command": "mcp-rest-adapter",
      "env": {
        "REST_ADAPTER_CONFIG": "/absolute/path/to/examples/rest-adapter.config.json"
      }
    },
    "filesystem": {
      "command": "mcp-filesystem",
      "env": {
        "MCP_FS_ROOTS": "/absolute/path/to/project"
      }
    }
  }
}
```

## Development

```bash
ruff check .
pytest
```

The test suite does not require a live PostgreSQL database; it validates the SQL guardrails, REST config behavior, and filesystem containment logic.
