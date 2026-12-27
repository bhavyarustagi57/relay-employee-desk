"""Private stdio server. No employee identifier or SQL supplied by clients."""

import os
import psycopg
from mcp.server.fastmcp import FastMCP

server = FastMCP("People operations")


@server.tool()
def leave_balance() -> int:
    """Annual leave days remaining for the configured demo account."""
    with psycopg.connect(os.environ["DATABASE_URL"], connect_timeout=3) as db:
        row = db.execute("SELECT remaining FROM my_balance").fetchone()
        if not row:
            raise ValueError("Missing employee")
        return row[0]


if __name__ == "__main__":
    server.run(transport="stdio")
