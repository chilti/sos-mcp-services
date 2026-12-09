"""
FastMCP Server for TlachIA Metrics Engine (port 8018).
Exposes corpus indicators calculation, summary table inspection, and institution benchmarking.
"""
import os
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

try:
    from fastmcp import FastMCP
except ImportError:
    from mcp.server.fastmcp import FastMCP

from services.tlachiametrics.tools import (
    tlachia_benchmark_institutions,
    tlachia_get_summary_table,
    tlachia_run_corpus_metrics,
)

mcp = FastMCP("tlachiametrics-engine")

mcp.tool()(tlachia_run_corpus_metrics)
mcp.tool()(tlachia_get_summary_table)
mcp.tool()(tlachia_benchmark_institutions)

if __name__ == "__main__":
    transport = os.getenv("MCP_TRANSPORT", "stdio").lower()
    if transport in ("http", "sse"):
        host = os.getenv("HOST", "0.0.0.0")
        port = int(os.getenv("PORT", 8018))
        mcp.settings.host = host
        mcp.settings.port = port
        mcp.settings.transport_security = None
        print(f"Iniciando tlachiametrics-engine en modo SSE (http://{host}:{port}/sse)...")
        mcp.run(transport="sse")
    else:
        mcp.run(transport="stdio")
