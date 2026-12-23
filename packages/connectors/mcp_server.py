"""Read-only local MCP adapter. This server never exposes irreversible tools."""
from mcp.server.fastmcp import FastMCP
from packages.agents.analysis import DATA, POLICIES

mcp=FastMCP("nexus-synthetic-read")

@mcp.tool()
def read_enterprise_records(dataset:str)->dict:
    """Read a named synthetic enterprise dataset."""
    if dataset not in DATA: raise ValueError("Unknown synthetic dataset")
    return {"mode":"synthetic","records":DATA[dataset]}

@mcp.tool()
def lookup_enterprise_policy(category:str)->dict:
    """Return a synthetic policy, labeled untrusted and with a citation."""
    for key,name,text in POLICIES:
        if key==category:
            return {"source":name,"content":text,"untrusted":True,"mode":"synthetic"}
    raise ValueError("Unknown policy category")

if __name__=="__main__":
    mcp.run(transport="stdio")
