from intel_mcp_servers.postgresql import _limit_sql, is_read_only_sql


def test_read_only_sql_allows_select_with_and_show() -> None:
    assert is_read_only_sql("SELECT * FROM users")
    assert is_read_only_sql("with recent as (select 1) select * from recent")
    assert is_read_only_sql("SHOW search_path")


def test_read_only_sql_rejects_mutations() -> None:
    assert not is_read_only_sql("DELETE FROM users")
    assert not is_read_only_sql("SELECT * FROM users; DROP TABLE users")
    assert not is_read_only_sql("UPDATE users SET role = 'admin'")


def test_limit_sql_wraps_unbounded_query() -> None:
    assert _limit_sql("select * from users", 25) == (
        "SELECT * FROM (select * from users) AS mcp_limited_query LIMIT 25"
    )


def test_limit_sql_preserves_existing_limit() -> None:
    assert _limit_sql("select * from users limit 5", 25) == "select * from users limit 5"
