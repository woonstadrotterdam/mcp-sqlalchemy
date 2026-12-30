import asyncio
import sqlite3

import pytest

from mcp_sqlalchemy.server import SQLAlchemyMCP


@pytest.mark.parametrize("tool", ["execute_query", "execute_read_query"])
def test_read_only_mode_blocks_write_that_starts_with_with(tmp_path, tool):
    path = tmp_path / "test.db"
    with sqlite3.connect(path) as db:
        db.execute("CREATE TABLE users (email TEXT)")
        db.execute("INSERT INTO users VALUES ('original')")

    async def attack():
        server = SQLAlchemyMCP(database_url=f"sqlite:///{path}")
        sql = "WITH x AS (SELECT 1) UPDATE users SET email = 'changed'"
        await server.call_tool(tool, {"sql": sql})
        await server.close()

    asyncio.run(attack())

    with sqlite3.connect(path) as db:
        assert db.execute("SELECT email FROM users").fetchall() == [("original",)]


def test_statement_behind_nested_comment_is_rejected():
    # PostgreSQL supports nested comments and executes the COPY statement
    sql = "/* /* */ select */ COPY users TO PROGRAM 'command'"

    async def attack():
        server = SQLAlchemyMCP(database_url="sqlite://")
        result = await server.call_tool("execute_read_query", {"sql": sql})
        await server.close()
        return str(result)

    assert "Only read-only queries" in asyncio.run(attack())
