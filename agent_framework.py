"""
Shared agent framework: Tool definitions, validation, and base Agent class.
Works with both simulated and real LLMs.
"""

import json
from dataclasses import dataclass
from typing import Any, Callable, Optional
from enum import Enum


class ToolStatus(Enum):
    """Status of a tool execution."""
    SUCCESS = "success"
    ERROR = "error"
    BLOCKED = "blocked"


@dataclass
class Tool:
    """Defines a tool (function) the agent can call.

    Schema validation ensures tool calls match the input specification.
    """
    name: str
    description: str
    input_schema: dict  # JSON Schema for validation
    handler: Callable  # The actual function to execute
    timeout_seconds: float = 30.0
    cost_usd: float = 0.0

    def validate_input(self, args: dict) -> tuple[bool, Optional[str]]:
        """Validate input args against schema. Returns (valid, error_msg)."""
        required = self.input_schema.get("required", [])
        properties = self.input_schema.get("properties", {})

        for key in required:
            if key not in args:
                return False, f"Missing required parameter: {key}"

        for key, value in args.items():
            if key not in properties:
                return False, f"Unknown parameter: {key}"

            expected_type = properties[key].get("type")
            if expected_type == "string" and not isinstance(value, str):
                return False, f"Parameter '{key}' must be a string, got {type(value).__name__}"
            elif expected_type == "number" and not isinstance(value, (int, float)):
                return False, f"Parameter '{key}' must be a number, got {type(value).__name__}"
            elif expected_type == "integer" and not isinstance(value, int):
                return False, f"Parameter '{key}' must be an integer, got {type(value).__name__}"

        return True, None

    def execute(self, args: dict) -> tuple[ToolStatus, Any]:
        """Execute the tool with validation. Returns (status, result)."""
        valid, error = self.validate_input(args)
        if not valid:
            return ToolStatus.ERROR, {"error": error}

        try:
            result = self.handler(**args)
            return ToolStatus.SUCCESS, result
        except Exception as e:
            return ToolStatus.ERROR, {"error": str(e)}


@dataclass
class Turn:
    """One perceive→reason→act→observe cycle."""
    turn_number: int
    user_input: str
    agent_thought: str
    tool_calls: list[dict]  # [{"name": "...", "args": {...}}]
    observations: list[dict]  # [{"tool": "...", "status": "...", "result": ...}]
    final_response: str
    lm_calls: int = 1
    total_tokens: int = 0

    def to_dict(self) -> dict:
        return {
            "turn": self.turn_number,
            "input": self.user_input,
            "thought": self.agent_thought,
            "calls": self.tool_calls,
            "observations": self.observations,
            "response": self.final_response,
            "lm_calls": self.lm_calls,
            "tokens": self.total_tokens,
        }


class Agent:
    """Base agent: maintains state, executes tools, logs turns."""

    def __init__(self, name: str, tools: list[Tool], system_prompt: str = ""):
        self.name = name
        self.tools = {tool.name: tool for tool in tools}
        self.system_prompt = system_prompt
        self.history: list[Turn] = []
        self.total_lm_calls = 0
        self.total_tokens = 0

    def get_tool_descriptions(self) -> str:
        """Format tools as prompt text for the LLM."""
        descriptions = []
        for tool in self.tools.values():
            schema_str = json.dumps(tool.input_schema, indent=2)
            descriptions.append(
                f"Tool: {tool.name}\n"
                f"Description: {tool.description}\n"
                f"Input Schema:\n{schema_str}\n"
            )
        return "\n---\n".join(descriptions)

    def log_turn(self, turn: Turn) -> None:
        """Record a turn in history."""
        self.history.append(turn)
        self.total_lm_calls += turn.lm_calls
        self.total_tokens += turn.total_tokens

    def get_metrics(self) -> dict:
        """Return aggregated metrics."""
        return {
            "total_turns": len(self.history),
            "total_lm_calls": self.total_lm_calls,
            "total_tokens": self.total_tokens,
            "total_tool_calls": sum(len(t.tool_calls) for t in self.history),
            "success_rate": self._calculate_success_rate(),
        }

    def _calculate_success_rate(self) -> float:
        """Estimate success (all tools succeeded or no tools called)."""
        if not self.history:
            return 1.0
        successful = 0
        for turn in self.history:
            if not turn.tool_calls:
                successful += 1
            else:
                all_succeeded = all(
                    obs.get("status") == "success"
                    for obs in turn.observations
                )
                if all_succeeded:
                    successful += 1
        return successful / len(self.history)

    def print_trace(self) -> None:
        """Pretty-print the agent's turn history."""
        print(f"\n{'='*70}")
        print(f"AGENT TRACE: {self.name}")
        print(f"{'='*70}\n")

        for turn in self.history:
            print(f"Turn {turn.turn_number}: {turn.user_input}")
            print(f"  Thought: {turn.agent_thought}")

            if turn.tool_calls:
                for call in turn.tool_calls:
                    print(f"  Tool Call: {call['name']}({json.dumps(call['args'])})")

                for obs in turn.observations:
                    status = obs.get("status", "unknown")
                    print(f"    → {obs['tool']}: {status}")
                    if status == "success":
                        print(f"       Result: {json.dumps(obs['result'], indent=8)}")
                    else:
                        print(f"       Error: {obs['result']}")

            print(f"  Response: {turn.final_response}\n")


# Simulated LLM for standalone testing (no API key needed)
class SimulatedLLM:
    """Keyword-matching LLM for deterministic, reproducible testing."""

    def __init__(self):
        self.call_count = 0

    def evaluate(self, prompt: str, tools: list[Tool]) -> tuple[str, list[dict]]:
        """Parse prompt for keywords → return thought + tool calls.

        This is NOT a real LLM. It demonstrates the agent loop without API calls.
        In production, replace this with a real LLM call (Gemini, Claude, etc).
        """
        self.call_count += 1

        tool_calls = []
        thought = "Analyzing the user's request..."
        prompt_lower = prompt.lower()

        # Match prompt keywords to tools
        for tool in tools:
            tool_name_lower = tool.name.lower()

            # Generic keyword matching
            if "ship" in prompt_lower and "lookup_ship" in tool_name_lower:
                # Extract shipment ID if present, else use default
                import re
                match = re.search(r'(SHIP-\d+)', prompt)
                shipment_id = match.group(1) if match else "SHIP-8842"
                tool_calls.append({"name": tool.name, "args": {"shipment_id": shipment_id}})
                thought = f"I should look up the shipment status for {shipment_id}."

            elif "delivery" in prompt_lower and "estimated_delivery" in tool_name_lower:
                import re
                match = re.search(r'(SHIP-\d+)', prompt)
                shipment_id = match.group(1) if match else "SHIP-8842"
                tool_calls.append({"name": tool.name, "args": {"shipment_id": shipment_id}})
                thought = f"I should check the estimated delivery time for {shipment_id}."

            elif "claim" in prompt_lower and "claim" in tool_name_lower:
                import re
                match = re.search(r'(CLM-\d+)', prompt)
                claim_id = match.group(1) if match else "CLM-3321"
                if "status" in tool_name_lower:
                    tool_calls.append({"name": tool.name, "args": {"claim_id": claim_id}})
                    thought = f"I should check the status of claim {claim_id}."

            elif "policy" in prompt_lower and "policy" in tool_name_lower:
                import re
                match = re.search(r'(POL-\d+)', prompt)
                policy_id = match.group(1) if match else "POL-5544"
                tool_calls.append({"name": tool.name, "args": {"policy_id": policy_id}})
                thought = f"I should check the coverage for policy {policy_id}."

            elif ("balance" in prompt_lower or "account" in prompt_lower) and "balance" in tool_name_lower:
                tool_calls.append({"name": tool.name, "args": {"account_id": "ACC-1001"}})
                thought = "I should check the account balance."

            elif "transfer" in prompt_lower and "transfer" in tool_name_lower:
                import re
                amount_match = re.search(r'\$?(\d+(?:\.\d+)?)', prompt)
                amount = float(amount_match.group(1)) if amount_match else 200.0
                tool_calls.append({
                    "name": tool.name,
                    "args": {
                        "account_id": "ACC-1001",
                        "from_account": "checking",
                        "to_account": "savings",
                        "amount": amount,
                    }
                })
                thought = f"I should transfer ${amount} between accounts."

        return thought, tool_calls
