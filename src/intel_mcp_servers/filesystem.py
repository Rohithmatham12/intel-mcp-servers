from __future__ import annotations

import fnmatch
import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("filesystem-mcp")


def configured_roots() -> list[Path]:
    raw = os.getenv("MCP_FS_ROOTS") or os.getenv("FILESYSTEM_ROOTS") or os.getcwd()
    roots = [Path(part).expanduser().resolve() for part in raw.split(os.pathsep) if part.strip()]
    if not roots:
        raise RuntimeError("No filesystem roots configured.")
    return roots


def resolve_safe_path(path: str, roots: list[Path] | None = None) -> Path:
    active_roots = roots or configured_roots()
    candidate = Path(path).expanduser()
    if not candidate.is_absolute():
        candidate = active_roots[0] / candidate
    resolved = candidate.resolve()

    for root in active_roots:
        try:
            resolved.relative_to(root)
            return resolved
        except ValueError:
            continue

    allowed = ", ".join(str(root) for root in active_roots)
    raise ValueError(f"Path is outside configured roots: {allowed}")


def path_info(path: Path) -> dict[str, Any]:
    stat = path.stat()
    return {
        "path": str(path),
        "name": path.name,
        "is_file": path.is_file(),
        "is_dir": path.is_dir(),
        "size": stat.st_size,
        "modified": stat.st_mtime,
    }


@mcp.tool()
def list_roots() -> list[str]:
    """List filesystem roots exposed by this server."""
    return [str(root) for root in configured_roots()]


@mcp.tool()
def list_directory(path: str = ".") -> list[dict[str, Any]]:
    """List files and directories under a configured root."""
    directory = resolve_safe_path(path)
    if not directory.is_dir():
        raise ValueError(f"{directory} is not a directory.")
    return [path_info(child) for child in sorted(directory.iterdir(), key=lambda item: item.name)]


@mcp.tool()
def read_file(path: str, max_bytes: int = 1_000_000) -> str:
    """Read a UTF-8 text file under a configured root."""
    target = resolve_safe_path(path)
    if not target.is_file():
        raise ValueError(f"{target} is not a file.")
    if target.stat().st_size > max_bytes:
        raise ValueError(f"{target} exceeds max_bytes={max_bytes}.")
    return target.read_text(encoding="utf-8")


@mcp.tool()
def write_file(path: str, content: str, create_parents: bool = False) -> dict[str, Any]:
    """Write a UTF-8 text file under a configured root."""
    target = resolve_safe_path(path)
    if create_parents:
        target.parent.mkdir(parents=True, exist_ok=True)
    if not target.parent.exists():
        raise ValueError(f"Parent directory does not exist: {target.parent}")
    target.write_text(content, encoding="utf-8")
    return path_info(target)


@mcp.tool()
def search_files(
    path: str = ".", pattern: str = "*", max_results: int = 100
) -> list[dict[str, Any]]:
    """Search files by glob pattern under a configured root."""
    root = resolve_safe_path(path)
    if not root.is_dir():
        raise ValueError(f"{root} is not a directory.")

    matches: list[dict[str, Any]] = []
    for child in root.rglob("*"):
        if len(matches) >= max_results:
            break
        if fnmatch.fnmatch(child.name, pattern):
            matches.append(path_info(child))
    return matches


@mcp.tool()
def stat_path(path: str) -> dict[str, Any]:
    """Return metadata for a file or directory under a configured root."""
    return path_info(resolve_safe_path(path))


def main() -> None:
    load_dotenv()
    configured_roots()
    mcp.run()


if __name__ == "__main__":
    main()
