"""
MCP Tool Adapter: Bridges real MCP servers into agent_framework.Tool objects
Runs each MCP server as a subprocess and adapts their tools for use with ClaudeAgent.
"""

import asyncio
import json
import subprocess
import threading
from typing import Optional, Callable, Any
from pathlib import Path

from agent_framework import Tool, ToolStatus


class MCPToolBridge:
    """
    Manages MCP server connections and tool adaptation.
    Runs MCP servers as stdio subprocesses and creates Tool wrappers.
    """

    def __init__(self):
        self.servers = {}  # {server_name: {"process": proc, "client": client, "tools": [...]}}
        self.loop: Optional[asyncio.AbstractEventLoop] = None
        self.loop_thread: Optional[threading.Thread] = None

    def start_background_loop(self):
        """Start an asyncio event loop in a background thread"""
        if self.loop_thread is None or not self.loop_thread.is_alive():
            self.loop = asyncio.new_event_loop()
            self.loop_thread = threading.Thread(target=self._run_loop, daemon=True)
            self.loop_thread.start()

    def _run_loop(self):
        """Run the background asyncio loop"""
        asyncio.set_event_loop(self.loop)
        self.loop.run_forever()

    def run_async(self, coro):
        """Schedule a coroutine on the background loop and wait for result"""
        if not self.loop or not self.loop.is_running():
            self.start_background_loop()
        future = asyncio.run_coroutine_threadsafe(coro, self.loop)
        return future.result(timeout=30)

    def launch_mcp_server(self, server_name: str, server_script: str) -> dict:
        """
        Launch an MCP server as a stdio subprocess.

        Args:
            server_name: e.g. "document-server"
            server_script: path to the MCP server script

        Returns:
            {"status": "success"/"error", "tools": [...] if success}
        """
        try:
            script_path = Path(server_script).resolve()
            if not script_path.exists():
                return {
                    "status": "error",
                    "message": f"Server script not found: {server_script}",
                }

            # Launch subprocess
            proc = subprocess.Popen(
                ["python", str(script_path)],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                bufsize=1,
            )

            # Try to connect via MCP client
            # For now, we'll create a simpler adapter that wraps subprocess communication
            self.servers[server_name] = {
                "process": proc,
                "script": server_script,
                "tools": [],
            }

            return {
                "status": "success",
                "server": server_name,
                "message": "Server launched",
            }

        except Exception as e:
            return {
                "status": "error",
                "message": f"Failed to launch {server_name}: {str(e)}",
            }

    def call_mcp_tool(self, server_name: str, tool_name: str, args: dict) -> dict:
        """
        Call a tool on a running MCP server via stdio JSON-RPC.

        Args:
            server_name: e.g. "document-server"
            tool_name: e.g. "parse_claim_document"
            args: tool arguments

        Returns:
            tool result dict
        """
        if server_name not in self.servers:
            return {
                "status": "error",
                "message": f"Server {server_name} not running",
            }

        try:
            proc = self.servers[server_name]["process"]

            # Send request as JSON-RPC (simplified for stdio)
            request = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": tool_name,
                "params": args,
            }
            request_str = json.dumps(request)

            # Write to stdin
            proc.stdin.write(request_str + "\n")
            proc.stdin.flush()

            # Read response from stdout (simple: wait for one line)
            response_str = proc.stdout.readline()
            if not response_str:
                return {
                    "status": "error",
                    "message": f"No response from {server_name}",
                }

            response = json.loads(response_str)

            # Extract result (handle both "result" and direct response)
            if "result" in response:
                return response["result"]
            else:
                return response

        except json.JSONDecodeError as e:
            return {
                "status": "error",
                "message": f"JSON parse error: {str(e)}",
            }
        except Exception as e:
            return {
                "status": "error",
                "message": f"Tool call failed: {str(e)}",
            }

    def build_tools_from_server(
        self, server_name: str, tool_definitions: list[dict]
    ) -> list[Tool]:
        """
        Convert MCP server tools into agent_framework.Tool objects.
        Each tool's handler is a closure that calls the MCP server.

        Args:
            server_name: server identifier
            tool_definitions: list of tool defs with name, description, input_schema

        Returns:
            list of Tool objects
        """
        tools = []

        for tool_def in tool_definitions:
            tool_name = tool_def.get("name", "unknown")
            description = tool_def.get("description", "")
            input_schema = tool_def.get("input_schema", {"type": "object", "properties": {}})

            # Create a handler closure that captures server_name and tool_name
            def make_handler(sn: str, tn: str):
                def handler(**kwargs) -> dict:
                    return self.call_mcp_tool(sn, tn, kwargs)
                return handler

            tool = Tool(
                name=tool_name,
                description=description,
                input_schema=input_schema,
                handler=make_handler(server_name, tool_name),
            )
            tools.append(tool)

        return tools

    def shutdown(self):
        """Shutdown all MCP servers"""
        for server_info in self.servers.values():
            proc = server_info.get("process")
            if proc:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()


# Predefined tool definitions for each MCP server
# (In production, these would be discovered dynamically)

DOCUMENT_SERVER_TOOLS = [
    {
        "name": "parse_claim_document",
        "description": "Parse and extract fields from a claim document",
        "input_schema": {
            "type": "object",
            "properties": {
                "claim_id": {"type": "string", "description": "Claim ID"},
                "document_id": {"type": "string", "description": "Document ID"},
            },
            "required": ["claim_id", "document_id"],
        },
    },
    {
        "name": "list_documents",
        "description": "List all documents for a claim",
        "input_schema": {
            "type": "object",
            "properties": {
                "claim_id": {"type": "string", "description": "Claim ID"},
            },
            "required": ["claim_id"],
        },
    },
]

DATABASE_SERVER_TOOLS = [
    {
        "name": "create_claim",
        "description": "Create a new claim in the database",
        "input_schema": {
            "type": "object",
            "properties": {
                "claim_number": {"type": "string"},
                "claimant_name": {"type": "string"},
                "policy_number": {"type": "string"},
                "incident_description": {"type": "string"},
                "claim_amount": {"type": "number"},
                "claimant_email": {"type": "string"},
                "incident_date": {"type": "string"},
                "incident_location": {"type": "string"},
            },
            "required": ["claim_number", "claimant_name", "policy_number", "incident_description", "claim_amount"],
        },
    },
    {
        "name": "get_claim",
        "description": "Retrieve a claim by ID",
        "input_schema": {
            "type": "object",
            "properties": {
                "claim_id": {"type": "string"},
            },
            "required": ["claim_id"],
        },
    },
    {
        "name": "update_claim_status",
        "description": "Update a claim's status",
        "input_schema": {
            "type": "object",
            "properties": {
                "claim_id": {"type": "string"},
                "status": {"type": "string"},
            },
            "required": ["claim_id", "status"],
        },
    },
    {
        "name": "list_claims",
        "description": "List all claims (paginated)",
        "input_schema": {
            "type": "object",
            "properties": {
                "limit": {"type": "number"},
                "offset": {"type": "number"},
            },
            "required": [],
        },
    },
    {
        "name": "insert_audit_log",
        "description": "Insert an audit log entry",
        "input_schema": {
            "type": "object",
            "properties": {
                "claim_id": {"type": "string"},
                "agent_name": {"type": "string"},
                "turn_number": {"type": "number"},
                "tool_name": {"type": "string"},
                "tool_args": {"type": "object"},
                "tool_status": {"type": "string"},
                "tool_result": {"type": "object"},
                "agent_thought": {"type": "string"},
            },
            "required": ["claim_id", "agent_name", "turn_number"],
        },
    },
]

RAG_SERVER_TOOLS = [
    {
        "name": "search_policy_docs",
        "description": "Search policy documents for relevant information",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query"},
                "top_k": {"type": "number", "description": "Number of results (default 3)"},
            },
            "required": ["query"],
        },
    },
    {
        "name": "list_policy_documents",
        "description": "List all indexed policy documents",
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": [],
        },
    },
]
