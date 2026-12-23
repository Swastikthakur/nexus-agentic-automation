"""Fixed local MCP subprocess. The model cannot pick a command, arguments or remote URL."""
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def local_mcp_records(dataset):
    params=StdioServerParameters(command=sys.executable,args=["-m","packages.connectors.mcp_server"])
    async with stdio_client(params) as (read,write):
        async with ClientSession(read,write) as session:
            await session.initialize()
            result=await session.call_tool("read_enterprise_records",arguments={"dataset":dataset})
            if result.isError: raise ValueError("MCP record retrieval failed")
            structured=getattr(result,"structuredContent",None)
            if isinstance(structured,dict): return structured
            import json
            return json.loads(result.content[0].text)
