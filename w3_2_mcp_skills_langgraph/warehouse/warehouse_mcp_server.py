from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

mcp = MCPServer('order')

@mcp.tool()
def get_blocked_orders():
    """Get the blocked orders from the backend"""
    pass