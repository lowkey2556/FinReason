"""MCP server exposing the safe calculator and the GST split helper over stdio.

Run with ``python -m finreason.agent.server`` (or ``finreason-mcp``).
"""

from __future__ import annotations

from mcp.server.mcpserver import MCPServer

from finreason.agent import tools

server = MCPServer("finreason-tools")
server.tool(description="Evaluate an arithmetic expression (numbers, + - * / ** %, parentheses).")(tools.calculator)
server.tool(description="Split GST on a taxable value into CGST/SGST (intra-state) or IGST (inter-state).")(tools.gst_split)


def main() -> None:
    """Serves the tools over stdio."""
    server.run("stdio")


if __name__ == "__main__":
    main()
