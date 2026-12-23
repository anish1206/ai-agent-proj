import asyncio
from fastmcp import Client
from pathlib import Path

SERVER_FILE = Path(__file__).resolve().parent.parent / "mcp_servers" / "knowledgeBase_server.py"

async def main():
    async with Client(Path(SERVER_FILE)) as client:
        tools = await client.list_tools()
        print(f"{SERVER_FILE} has {len(tools)} tools\n")

        for tool in tools:
            print("Tool name: ", tool.name)
            print("Description: ", tool.description)
            print("Inputs: ", tool.input_schema)

            result = await client.call_tool(tool.name, {"query":"What is the maternity leave policy?"})
            print("Result: ", result)
            print()

asyncio.run(main())