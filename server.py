# server.py
import os
import psycopg2
from dotenv import load_dotenv
from mcp.server.fastmcp import FastMCP
import logging
import requests

logging.basicConfig(level=logging.INFO)

load_dotenv()
# DB_URL = os.getenv("DATABASE_URL")
CONFIG_SERVICE_URL = "http://localhost:8000/get_connection"


def get_conn():
    resp = requests.get(CONFIG_SERVICE_URL).json()
    if "error" in resp:
        raise RuntimeError("No DB configured. Call /set_connection first.")
    return psycopg2.connect(**resp)


server = FastMCP("postgres-server")


@server.tool()
def list_tables() -> dict:
    """List all tables in the public schema"""
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT table_name 
        FROM information_schema.tables 
        WHERE table_schema='public' AND table_type='BASE TABLE';
    """
    )
    rows = [r[0] for r in cur.fetchall()]
    cur.close()
    conn.close()
    return {"tables": rows}


@server.tool()
def select_query(query: str) -> dict:
    """Run a SELECT query and return rows as JSON"""
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(query)
    rows = cur.fetchall()
    cols = [desc[0] for desc in cur.description]
    cur.close()
    conn.close()
    return {"columns": cols, "rows": rows}


@server.tool()
def execute_query(query: str) -> dict:
    """Run INSERT/UPDATE/DELETE queries"""
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(query)
    conn.commit()
    affected = cur.rowcount
    cur.close()
    conn.close()
    return {"status": "success", "rows_affected": affected}


if __name__ == "__main__":
    logging.info("🚀 MCP Postgres server started. Waiting for client...")
    server.run()
