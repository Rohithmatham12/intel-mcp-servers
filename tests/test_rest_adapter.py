import pytest
from pydantic import TypeAdapter

from intel_mcp_servers.rest_adapter import EndpointConfig, build_url


def make_endpoint() -> EndpointConfig:
    return TypeAdapter(EndpointConfig).validate_python(
        {
            "base_url": "https://api.example.com/v1",
            "allowed_methods": ["GET", "POST"],
        }
    )


def test_build_url_joins_relative_paths() -> None:
    assert build_url(make_endpoint(), "/users") == "https://api.example.com/v1/users"


def test_build_url_rejects_absolute_urls() -> None:
    with pytest.raises(ValueError, match="Path must be relative"):
        build_url(make_endpoint(), "https://evil.example.com/users")


def test_endpoint_config_defaults_to_get_only() -> None:
    endpoint = TypeAdapter(EndpointConfig).validate_python(
        {"base_url": "https://api.example.com"}
    )
    assert endpoint.allowed_methods == ["GET"]
