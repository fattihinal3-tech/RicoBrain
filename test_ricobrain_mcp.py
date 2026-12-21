import asyncio
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory, TemporaryFile
import unittest


@unittest.skipUnless(importlib.util.find_spec("mcp"), "Install the optional MCP dependency")
class MCPStdioTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        temp = TemporaryDirectory(dir=".")
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.root = self.base / "notes"
        self.root.mkdir()
        self.outside = self.base / "outside.md"
        self.outside.write_text("# Outside\nOutside marker", encoding="utf8")
        for folder in ("Gezi", "Ofis"):
            (self.root / folder).mkdir()
            (self.root / folder / "Plan.md").write_text("# Plan\nÖnce\nİzmir ışık\nSonra\n", encoding="utf8")
        (self.root / "Top.md").write_text("# Top\nRoot marker\n", encoding="utf8")
        (self.root / "unreadable.md").write_bytes(b"\xff")
        os.link(self.outside, self.root / "linked.md")

    def command(self, *args):
        return [sys.executable, "-m", "ricobrain", "--vault", str(self.root), *args]

    def snapshot(self):
        return {p.relative_to(self.base): p.read_bytes() for p in self.base.rglob("*") if p.is_file()}

    async def test_real_client_matches_cli_and_keeps_vault_read_only(self):
        from mcp import Client, StdioServerParameters
        from mcp.client.stdio import stdio_client

        before = self.snapshot()
        argv = self.command("mcp")
        params = StdioServerParameters(command=argv[0], args=argv[1:])
        search_args = {"query": "izmir ışık", "recursive": True, "words": True}
        expected_search = subprocess.check_output(self.command("search", "izmir ışık", "-r", "--words"),
                                                  encoding="utf8", stderr=subprocess.PIPE)
        expected_brief = subprocess.check_output(self.command("brief", "izmir ışık", "-r", "--words",
                                                              "--context", "1"),
                                                 encoding="utf8", stderr=subprocess.PIPE)
        with TemporaryFile(mode="w+t", encoding="utf8") as diagnostics:
            for mode in ("auto", "legacy"):
                with self.subTest(mode=mode):
                    # Bind errlog without opening any persistent client configuration.
                    async with Client(stdio_client(params, errlog=diagnostics), mode=mode,
                                      read_timeout_seconds=10) as client:
                        tools = (await client.list_tools()).tools
                        self.assertEqual({tool.name for tool in tools}, {"search", "brief"})
                        for tool in tools:
                            advertised = tool.model_dump(by_alias=True)
                            self.assertTrue(advertised["annotations"]["readOnlyHint"])
                            self.assertFalse(advertised["inputSchema"]["additionalProperties"])
                            properties = advertised["inputSchema"]["properties"]
                            self.assertFalse({"path", "root", "vault"} & properties.keys())
                            self.assertIn("top level", tool.description)
                            self.assertIn("recursive=true", tool.description)
                            self.assertIs(properties["recursive"]["default"], False)
                            self.assertIn("subfolders", properties["recursive"]["description"])
                        for name in ("search", "brief"):
                            nested_query = {"query": search_args["query"], "words": True}
                            default_miss = await client.call_tool(name, nested_query)
                            self.assertFalse(default_miss.model_dump(by_alias=True)["isError"])
                            self.assertEqual(default_miss.content[0].text, "No matches.\nOnly top-level notes were searched. "
                                             "Retry with recursive=true to include subfolders.\n")
                            explicit_miss = await client.call_tool(name, {**nested_query, "recursive": False})
                            self.assertFalse(explicit_miss.model_dump(by_alias=True)["isError"])
                            self.assertEqual(explicit_miss.content[0].text, "No matches.\n")
                            recursive_miss = await client.call_tool(name, {"query": "Outside marker", "recursive": True})
                            self.assertFalse(recursive_miss.model_dump(by_alias=True)["isError"])
                            self.assertEqual(recursive_miss.content[0].text, "No matches.\n")
                            root_hit = await client.call_tool(name, {"query": "Root marker"})
                            cli_root_hit = subprocess.check_output(self.command(name, "Root marker"),
                                                                   encoding="utf8", stderr=subprocess.PIPE)
                            self.assertEqual(root_hit.content[0].text, cli_root_hit)
                        search = await client.call_tool("search", search_args)
                        self.assertEqual(search.content[0].text, expected_search)
                        brief = await client.call_tool("brief", {**search_args, "context": 1})
                        self.assertEqual(brief.content[0].text, expected_brief)
                        for folder in ("Gezi", "Ofis"):
                            self.assertIn(f"Source: [[{folder}/Plan]] (lines 2–4)", brief.content[0].text)
                        ascii_query = {**search_args, "query": "izmir isik"}
                        for name, options, expected in (
                            ("search", {}, expected_search),
                            ("brief", {"context": 1}, expected_brief),
                        ):
                            miss = await client.call_tool(name, {**ascii_query, **options})
                            self.assertEqual(miss.content[0].text, "No matches.\n")
                            fallback = await client.call_tool(name, {**ascii_query, **options, "turkish_ascii": True})
                            self.assertEqual(fallback.content[0].text, expected)
                        for name, args in (
                            ("search", {**search_args, "root": str(self.base)}),
                            ("search", {"query": " "}),
                            ("search", {"query": ["izmir"]}),
                            ("search", {**search_args, "limit": 0}),
                            ("brief", {**search_args, "context": 6}),
                            ("add", {"title": "New note"}),
                        ):
                            result = await client.call_tool(name, args)
                            self.assertTrue(result.model_dump(by_alias=True)["isError"], (name, args, result))
                        for query in ("Outside marker", "../outside.md", self.outside.as_posix()):
                            result = await client.call_tool("search", {"query": query, "recursive": True})
                            self.assertEqual(result.content[0].text, "No matches.\n")
            diagnostics.seek(0)
            self.assertIn("Skipped unreadable note: unreadable.md", diagnostics.read())
        self.assertEqual(self.snapshot(), before)

    def test_startup_errors_leave_stdout_empty(self):
        for args in ([sys.executable, "-m", "ricobrain", "mcp"],
                     self.command("mcp")[:3] + ["--vault", str(self.outside), "mcp"]):
            result = subprocess.run(args, capture_output=True, timeout=10)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, b"")
            self.assertIn(b"error:", result.stderr)

    async def test_bad_wire_message_does_not_pollute_stdout(self):
        def read_message(line):
            message = json.loads(line)
            self.assertEqual(message["jsonrpc"], "2.0")
            return message

        with TemporaryFile() as diagnostics:
            process = await asyncio.create_subprocess_exec(
                *self.command("mcp"), stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE, stderr=diagnostics)

            async def send(*lines):
                wire = "\n".join(line if isinstance(line, str) else json.dumps(line) for line in lines)
                process.stdin.write((wire + "\n").encode("utf8"))
                await process.stdin.drain()

            async def receive_result(request_id):
                while line := await process.stdout.readline():
                    message = read_message(line)
                    if message.get("id") == request_id:
                        self.assertIn("result", message)
                        return message["result"]
                self.fail(f"MCP stdout closed before response {request_id}")

            async def exchange():
                await send({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
                    "protocolVersion": "2025-11-25", "capabilities": {},
                    "clientInfo": {"name": "RicoBrain protocol test", "version": "1"}}})
                self.assertIn("protocolVersion", await receive_result(1))
                await send({"jsonrpc": "2.0", "method": "notifications/initialized"},
                           "{invalid JSON", {"jsonrpc": "2.0", "id": 2, "method": "ping"})
                await receive_result(2)

            try:
                await asyncio.wait_for(exchange(), timeout=15)
                # Only close stdin after the ping response has been received.
                process.stdin.close()
                remaining, _ = await asyncio.wait_for(process.communicate(), timeout=10)
                diagnostics.seek(0)
                self.assertEqual(process.returncode, 0, diagnostics.read().decode("utf8", errors="replace"))
                for line in remaining.splitlines():
                    read_message(line)
            finally:
                if process.returncode is None:
                    try:
                        process.kill()
                    except ProcessLookupError:
                        pass
                    await asyncio.wait_for(process.communicate(), timeout=10)
