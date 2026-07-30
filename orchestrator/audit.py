"""
Audit logging for ClaimFlow AI.
Logs every agent turn and tool call to both Postgres and a local JSONL file.
"""

import json
from pathlib import Path
from datetime import datetime
from typing import Optional
from agent_framework import Turn


class AuditLogger:
    """Logs agent activity to Postgres (via MCP) and local JSONL file"""

    def __init__(self, database_bridge=None, log_dir: str = "logs"):
        """
        Args:
            database_bridge: MCPToolBridge instance for calling database MCP server
            log_dir: directory for local JSONL audit log
        """
        self.database_bridge = database_bridge
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)
        self.audit_log_path = self.log_dir / "audit_log.jsonl"

    def log_turn(
        self,
        claim_id: str,
        agent_name: str,
        turn: Turn,
    ) -> None:
        """
        Log a single agent turn to both Postgres and JSONL.

        Args:
            claim_id: the claim UUID
            agent_name: agent name (e.g. "IntakeAgent")
            turn: Turn object from the agent loop
        """
        # Log each tool call
        for tool_call, observation in zip(turn.tool_calls, turn.observations):
            self._log_single_call(
                claim_id=claim_id,
                agent_name=agent_name,
                turn_number=turn.turn_number,
                tool_call=tool_call,
                observation=observation,
                agent_thought=turn.agent_thought,
            )

    def _log_single_call(
        self,
        claim_id: str,
        agent_name: str,
        turn_number: int,
        tool_call: dict,
        observation: dict,
        agent_thought: Optional[str] = None,
    ) -> None:
        """Log a single tool call and result"""
        tool_name = tool_call.get("name")
        tool_args = tool_call.get("args", {})
        tool_status = observation.get("status")
        tool_result = observation.get("result")

        # Log to JSONL (always works, doesn't depend on Postgres)
        self._log_to_jsonl(
            claim_id=claim_id,
            agent_name=agent_name,
            turn_number=turn_number,
            tool_name=tool_name,
            tool_args=tool_args,
            tool_status=tool_status,
            tool_result=tool_result,
            agent_thought=agent_thought,
        )

        # Log to Postgres (if bridge available)
        if self.database_bridge:
            self._log_to_postgres(
                claim_id=claim_id,
                agent_name=agent_name,
                turn_number=turn_number,
                tool_name=tool_name,
                tool_args=tool_args,
                tool_status=tool_status,
                tool_result=tool_result,
                agent_thought=agent_thought,
            )

    def _log_to_jsonl(
        self,
        claim_id: str,
        agent_name: str,
        turn_number: int,
        tool_name: Optional[str],
        tool_args: dict,
        tool_status: str,
        tool_result,
        agent_thought: Optional[str],
    ) -> None:
        """Append entry to local JSONL file"""
        try:
            entry = {
                "timestamp": datetime.utcnow().isoformat(),
                "claim_id": claim_id,
                "agent_name": agent_name,
                "turn_number": turn_number,
                "tool_name": tool_name,
                "tool_args": tool_args,
                "tool_status": tool_status,
                "tool_result": tool_result,
                "agent_thought": agent_thought,
            }
            with open(self.audit_log_path, "a") as f:
                f.write(json.dumps(entry) + "\n")
        except Exception as e:
            print(f"Error writing to JSONL audit log: {e}")

    def _log_to_postgres(
        self,
        claim_id: str,
        agent_name: str,
        turn_number: int,
        tool_name: Optional[str],
        tool_args: dict,
        tool_status: str,
        tool_result,
        agent_thought: Optional[str],
    ) -> None:
        """Insert entry into Postgres via database MCP server"""
        try:
            result = self.database_bridge.call_mcp_tool(
                "database-server",
                "insert_audit_log",
                {
                    "claim_id": claim_id,
                    "agent_name": agent_name,
                    "turn_number": turn_number,
                    "tool_name": tool_name,
                    "tool_args": tool_args,
                    "tool_status": tool_status,
                    "tool_result": tool_result,
                    "agent_thought": agent_thought,
                },
            )
            if result.get("status") != "success":
                print(f"Warning: Postgres audit log insert failed: {result.get('message')}")
        except Exception as e:
            print(f"Error logging to Postgres: {e}")
