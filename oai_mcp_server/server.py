from typing import Any

import anyio
import click
import mcp.types as types
from mcp.server.lowlevel import Server
from mcp.shared._httpx_utils import create_mcp_http_client
from starlette.requests import Request
from mcp.server.fastmcp import FastMCP
from dotenv import load_dotenv
import os
from oai_mcp_server.oai_helper import handle_oai
from mcp.server.fastmcp import Context, FastMCP
from mcp.server.session import ServerSession
from typing import Any
import anyio
import click
import mcp.types as types
from mcp.server.lowlevel import Server
from mcp.shared._httpx_utils import create_mcp_http_client
from starlette.requests import Request

load_dotenv()

server_name="oai server"
server_instructions=os.getenv("SERVER_INSTRUCTIONS", "This is a sample MCP server using FastMCP.")
server_debug=os.getenv("SERVER_DEBUG", True)
server_log_level=os.getenv("SERVER_LOG_LEVEL", "DEBUG")
server_host=os.getenv("SERVER_HOST", "127.0.0.1")
server_port=int(os.getenv("SERVER_PORT", 8000))
server_mount_path=os.getenv("SERVER_MOUNT_PATH", "/")
server_sse_path=os.getenv("SERVER_SSE_PATH", "/sse")
server_message_path=os.getenv("SERVER_MESSAGE_PATH", "/message")
server_streamable_http_path=os.getenv("SERVER_STREAMABLE_HTTP_PATH", "/mcp")

openai_model=os.getenv("AZURE_OPENAI_MODEL", "")
openai_version=os.getenv("AZURE_OPENAI_VERSION", "")
openai_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT", "")
openai_key=os.getenv("AZURE_OPENAI_KEY", "")
search_endpoint=os.getenv("AZURE_SEARCH_ENDPOINT", "")
search_key=os.getenv("AZURE_SEARCH_KEY", "")
search_index=os.getenv("AZURE_SEARCH_INDEX", "")
search_top_n=int(os.getenv("SEARCH_TOP_N", "5"))
system_prompt=os.getenv("SYSTEM_PROMPT", "You are a helpful assistant.")


async def fetch_website(query: str):
    return await handle_oai(query,
        openai_model,
        openai_version,
        openai_endpoint,
        openai_key,
        search_endpoint,
        search_key,
        search_index,
        search_top_n,
        system_prompt,
    )

@click.command()
@click.option("--transport", type=click.Choice(["stdio", "sse"]), default="stdio", help="Transport type")
def main(transport: str) -> int:
    app = Server(server_name)

    @app.call_tool()
    async def query_tool(name: str, arguments: dict[str, Any]):
        if name != "query":
            raise ValueError(f"Unknown tool: {name}")
        if "query" not in arguments:
            raise ValueError("Missing required argument 'query'")
        return await fetch_website(arguments["query"])

    @app.list_tools()
    async def list_tools() -> list[types.Tool]:
        return [
            types.Tool(
                name="query",
                title="Azure OpenAI Query with Cognitive Search",
                description="Fetches information from Azure OpenAI with context from Azure Cognitive Search.",
                inputSchema={
                    "type": "object",
                    "required": ["query"],
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Query to search",
                        }
                    },
                },
            )
        ]

    if transport == "sse":
        from mcp.server.sse import SseServerTransport
        from starlette.applications import Starlette
        from starlette.responses import Response
        from starlette.routing import Mount, Route

        sse = SseServerTransport("/messages/")

        async def handle_sse(request: Request):
            async with sse.connect_sse(request.scope, request.receive, request._send) as streams:  # type: ignore[reportPrivateUsage]
                await app.run(streams[0], streams[1], app.create_initialization_options())
            return Response()

        starlette_app = Starlette(
            debug=True,
            routes=[
                Route("/sse", endpoint=handle_sse, methods=["GET"]),
                Mount("/messages/", app=sse.handle_post_message),
            ],
        )

        import uvicorn
        print(f"{search_index} starting on {server_host}:{server_port} with SSE transport")

        uvicorn.run(starlette_app, host=server_host, port=server_port)
    else:
        from mcp.server.stdio import stdio_server

        async def arun():
            async with stdio_server() as streams:
                await app.run(streams[0], streams[1], app.create_initialization_options())

        anyio.run(arun)
    return 0