"""Local stdio adapter for a single read-only RicoBrain vault."""

import asyncio
from typing import Annotated

from mcp import types
from mcp.server import Server
from mcp.server.stdio import stdio_server
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError

from ricobrain import format_brief, format_search


class SearchArguments(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    query: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    recursive: bool = Field(default=False, description="Set to true to include subfolders of the configured vault.")
    words: bool = False
    turkish_ascii: bool = Field(default=False, description="Ignore Turkish diacritics if normal matching finds nothing.")
    any_term: bool = False
    limit: Annotated[int, Field(ge=1, le=100)] = 5


class BriefArguments(SearchArguments):
    context: Annotated[int, Field(ge=0, le=5)] = 0


def tool_result(text, *, error=False):
    return types.CallToolResult(content=[types.TextContent(type="text", text=text)], isError=error)


def create_server(vault):
    scope = ("The default scope is the top level of the configured vault. "
             "Use recursive=true to include subfolders, or retry with it after a top-level miss.")
    tools = {
        "search": (SearchArguments, format_search, f"Find Markdown notes. {scope}"),
        "brief": (BriefArguments, format_brief, f"Quote matching notes with source paths and line ranges. {scope}"),
    }

    async def list_tools(_context, _params):
        return types.ListToolsResult(tools=[
            types.Tool(name=name, description=description, inputSchema=model.model_json_schema(),
                       annotations=types.ToolAnnotations(readOnlyHint=True, openWorldHint=False))
            for name, (model, _, description) in tools.items()
        ])

    async def call_tool(_context, params):
        if params.name not in tools:
            return tool_result("Unknown tool. Choose search or brief.", error=True)
        model, formatter, _ = tools[params.name]
        try:
            args = model.model_validate(params.arguments or {})
        except ValidationError:
            return tool_result("Invalid arguments. Check the selected tool's input schema.", error=True)
        try:
            hits = await asyncio.to_thread(vault.search, **args.model_dump(exclude={"limit"}))
        except (OSError, RuntimeError):
            return tool_result("Cannot read the configured notes directory.", error=True)
        if hits:
            return tool_result(formatter(hits[:args.limit]))
        if "recursive" not in args.model_fields_set:
            return tool_result("No matches.\nOnly top-level notes were searched. "
                               "Retry with recursive=true to include subfolders.\n")
        return tool_result("No matches.\n")

    return Server("RicoBrain", on_list_tools=list_tools, on_call_tool=call_tool)


def run_server(vault):
    server = create_server(vault)

    async def run_stdio():
        async with stdio_server() as (incoming, outgoing):
            await server.run(incoming, outgoing, server.create_initialization_options())

    asyncio.run(run_stdio())
