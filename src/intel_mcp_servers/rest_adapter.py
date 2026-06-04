from __future__ import annotations

import os
from typing import Any, Literal
from urllib.parse import urljoin

import httpx
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel, Field, HttpUrl, ValidationError

from intel_mcp_servers.config import load_json_config

mcp = FastMCP("rest-adapter-mcp")


class EndpointConfig(BaseModel):
    base_url: HttpUrl
    allowed_methods: list[Literal["GET", "POST", "PUT", "PATCH", "DELETE"]] = Field(
        default_factory=lambda: ["GET"]
    )
    default_headers: dict[str, str] = Field(default_factory=dict)
    timeout_seconds: float = 10


class RestConfig(BaseModel):
    endpoints: dict[str, EndpointConfig] = Field(default_factory=dict)


def load_rest_config() -> RestConfig:
    raw = load_json_config(os.getenv("REST_ADAPTER_CONFIG"))
    try:
        return RestConfig.model_validate(raw)
    except ValidationError as exc:
        raise ValueError(f"Invalid REST_ADAPTER_CONFIG: {exc}") from exc


def build_url(endpoint: EndpointConfig, path: str) -> str:
    normalized_base = str(endpoint.base_url).rstrip("/") + "/"
    normalized_path = path.lstrip("/")
    if normalized_path.startswith(("http://", "https://")):
        raise ValueError("Path must be relative to the configured base_url.")
    return urljoin(normalized_base, normalized_path)


async def perform_request(
    endpoint_name: str,
    method: str = "GET",
    path: str = "/",
    query: dict[str, Any] | None = None,
    json_body: dict[str, Any] | list[Any] | None = None,
    headers: dict[str, str] | None = None,
) -> dict[str, Any]:
    config = load_rest_config()
    endpoint = config.endpoints.get(endpoint_name)
    if endpoint is None:
        raise ValueError(f"Unknown endpoint '{endpoint_name}'.")

    requested_method = method.upper()
    if requested_method not in endpoint.allowed_methods:
        raise ValueError(f"{requested_method} is not allowed for endpoint '{endpoint_name}'.")

    merged_headers = {**endpoint.default_headers, **(headers or {})}
    async with httpx.AsyncClient(timeout=endpoint.timeout_seconds) as client:
        response = await client.request(
            requested_method,
            build_url(endpoint, path),
            params=query,
            json=json_body,
            headers=merged_headers,
        )

    content_type = response.headers.get("content-type", "")
    body: Any = response.json() if "application/json" in content_type else response.text

    return {
        "status_code": response.status_code,
        "headers": dict(response.headers),
        "body": body,
    }


@mcp.tool()
def list_endpoints() -> list[dict[str, Any]]:
    """List configured REST endpoint names and allowed methods."""
    config = load_rest_config()
    return [
        {
            "name": name,
            "base_url": str(endpoint.base_url),
            "allowed_methods": endpoint.allowed_methods,
        }
        for name, endpoint in sorted(config.endpoints.items())
    ]


@mcp.tool()
async def request(
    endpoint_name: str,
    method: str = "GET",
    path: str = "/",
    query: dict[str, Any] | None = None,
    json_body: dict[str, Any] | list[Any] | None = None,
    headers: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Send an HTTP request to an allowlisted endpoint."""
    return await perform_request(endpoint_name, method, path, query, json_body, headers)


def main() -> None:
    load_dotenv()
    if not load_rest_config().endpoints:
        raise RuntimeError("Set REST_ADAPTER_CONFIG to a JSON config string or file path.")
    mcp.run()


if __name__ == "__main__":
    main()
