#!/usr/bin/env python3
"""
MCP Server for Agent Management

Exposes agent tools as MCP resources that Claude can discover and use.
Allows Claude Desktop to run agents directly through MCP.

Usage:
  - Add to claude_desktop_config.json
  - Restart Claude Desktop
  - All agent tools become available in Claude
"""

import json
import sys
from typing import Any, Optional
from agent_framework import Tool, Agent, SimulatedLLM

# ============================================================================
# DEFINE TOOLS (Same as prototypes)
# ============================================================================

def lookup_shipment(shipment_id: str) -> dict:
    shipments = {
        "SHIP-8842": {
            "status": "in_transit",
            "current_location": "Chicago, IL",
            "eta": "2024-08-02",
            "carrier": "FedEx",
        },
        "SHIP-9901": {
            "status": "delivered",
            "delivered_date": "2024-07-20",
            "signature": "John D.",
        },
    }
    return shipments.get(shipment_id, {"error": "Shipment not found"})


def get_estimated_delivery(shipment_id: str) -> dict:
    return {
        "shipment_id": shipment_id,
        "estimated_delivery": "2024-08-02",
        "confidence": "high",
    }


def get_claim_status(claim_id: str) -> dict:
    claims = {
        "CLM-3321": {
            "status": "under_review",
            "amount": 5000,
            "submitted_date": "2024-07-15",
        },
        "CLM-1107": {
            "status": "approved",
            "amount": 2500,
            "payout_date": "2024-07-25",
        },
    }
    return claims.get(claim_id, {"error": "Claim not found"})


def check_policy_coverage(policy_id: str) -> dict:
    return {
        "policy_id": policy_id,
        "coverage_limit": 100000,
        "deductible": 500,
        "active": True,
    }


def get_account_balance(account_id: str) -> dict:
    accounts = {
        "ACC-1001": {"checking": 1500.0, "savings": 5000.0},
    }
    return accounts.get(account_id, {"error": "Account not found"})


def transfer_funds(account_id: str, from_account: str, to_account: str, amount: float) -> dict:
    return {
        "transaction_id": "TXN-12345",
        "from": from_account,
        "to": to_account,
        "amount": amount,
        "status": "success",
    }


# ============================================================================
# AGENT DEFINITIONS
# ============================================================================

AGENTS_CONFIG = {
    "logistics": {
        "description": "Track shipments and delivery estimates",
        "tools": [
            Tool(
                name="lookup_shipment",
                description="Look up shipment status by ID",
                input_schema={
                    "type": "object",
                    "properties": {
                        "shipment_id": {"type": "string", "description": "Shipment ID (e.g., SHIP-8842)"}
                    },
                    "required": ["shipment_id"],
                },
                handler=lookup_shipment,
            ),
            Tool(
                name="get_estimated_delivery",
                description="Get estimated delivery time",
                input_schema={
                    "type": "object",
                    "properties": {
                        "shipment_id": {"type": "string", "description": "Shipment ID"}
                    },
                    "required": ["shipment_id"],
                },
                handler=get_estimated_delivery,
            ),
        ],
    },
    "insurance": {
        "description": "Check claims and policy coverage",
        "tools": [
            Tool(
                name="get_claim_status",
                description="Check insurance claim status",
                input_schema={
                    "type": "object",
                    "properties": {
                        "claim_id": {"type": "string", "description": "Claim ID (e.g., CLM-3321)"}
                    },
                    "required": ["claim_id"],
                },
                handler=get_claim_status,
            ),
            Tool(
                name="check_policy_coverage",
                description="Check policy coverage limits",
                input_schema={
                    "type": "object",
                    "properties": {
                        "policy_id": {"type": "string", "description": "Policy ID"}
                    },
                    "required": ["policy_id"],
                },
                handler=check_policy_coverage,
            ),
        ],
    },
    "banking": {
        "description": "Manage accounts and transfers",
        "tools": [
            Tool(
                name="get_account_balance",
                description="Get account balance",
                input_schema={
                    "type": "object",
                    "properties": {
                        "account_id": {"type": "string", "description": "Account ID (e.g., ACC-1001)"}
                    },
                    "required": ["account_id"],
                },
                handler=get_account_balance,
            ),
            Tool(
                name="transfer_funds",
                description="Transfer funds between accounts",
                input_schema={
                    "type": "object",
                    "properties": {
                        "account_id": {"type": "string", "description": "Account ID"},
                        "from_account": {"type": "string", "description": "Source account (checking/savings)"},
                        "to_account": {"type": "string", "description": "Destination account"},
                        "amount": {"type": "number", "description": "Amount to transfer"},
                    },
                    "required": ["account_id", "from_account", "to_account", "amount"],
                },
                handler=transfer_funds,
            ),
        ],
    ),
}


# ============================================================================
# MCP SERVER IMPLEMENTATION
# ============================================================================

class MCPAgentServer:
    """MCP Server exposing agents and their tools."""

    def __init__(self):
        self.agents = {}
        self.initialize_agents()

    def initialize_agents(self) -> None:
        """Create agent instances."""
        for agent_name, config in AGENTS_CONFIG.items():
            self.agents[agent_name] = Agent(
                name=agent_name,
                tools=config["tools"],
                system_prompt=f"You are a helpful {agent_name} agent."
            )

    def handle_request(self, request: dict) -> dict:
        """Handle MCP requests from Claude."""
        request_type = request.get("type")

        if request_type == "list_tools":
            return self.list_tools()
        elif request_type == "execute_tool":
            return self.execute_tool(request)
        elif request_type == "list_agents":
            return self.list_agents()
        elif request_type == "run_agent":
            return self.run_agent(request)
        else:
            return {"error": f"Unknown request type: {request_type}"}

    def list_tools(self) -> dict:
        """List all available tools across all agents."""
        tools = []
        for agent_name, agent in self.agents.items():
            for tool in agent.tools.values():
                tools.append({
                    "name": f"{agent_name}_{tool.name}",
                    "description": tool.description,
                    "agent": agent_name,
                    "tool": tool.name,
                    "input_schema": tool.input_schema,
                })
        return {"tools": tools}

    def execute_tool(self, request: dict) -> dict:
        """Execute a tool directly."""
        tool_name = request.get("tool")  # e.g., "logistics_lookup_shipment"
        args = request.get("args", {})

        # Parse agent and tool name
        parts = tool_name.split("_", 1)
        if len(parts) != 2:
            return {"error": f"Invalid tool name: {tool_name}"}

        agent_name, actual_tool = parts
        agent_name = agent_name.lower()

        if agent_name not in self.agents:
            return {"error": f"Agent not found: {agent_name}"}

        agent = self.agents[agent_name]
        if actual_tool not in agent.tools:
            return {"error": f"Tool not found: {actual_tool}"}

        # Execute
        status, result = agent.tools[actual_tool].execute(args)
        return {
            "status": status.value,
            "result": result,
        }

    def list_agents(self) -> dict:
        """List all available agents."""
        agents = []
        for agent_name, config in AGENTS_CONFIG.items():
            agents.append({
                "name": agent_name,
                "description": config["description"],
                "tools": [t.name for t in config["tools"]],
            })
        return {"agents": agents}

    def run_agent(self, request: dict) -> dict:
        """Run an agent with a query."""
        agent_name = request.get("agent", "").lower()
        query = request.get("query", "")
        max_turns = request.get("max_turns", 3)

        if agent_name not in self.agents:
            return {"error": f"Agent not found: {agent_name}"}

        if not query:
            return {"error": "Query is required"}

        agent = self.agents[agent_name]

        # Run with simulated LLM
        llm = SimulatedLLM()
        thought, tool_calls = llm.evaluate(query, agent.tools.values())

        observations = []
        for call in tool_calls:
            tool_name = call["name"]
            args = call.get("args", {})
            status, result = agent.tools[tool_name].execute(args)
            observations.append({
                "tool": tool_name,
                "status": status.value,
                "result": result,
            })

        return {
            "agent": agent_name,
            "query": query,
            "thought": thought,
            "tool_calls": tool_calls,
            "observations": observations,
            "metrics": agent.get_metrics(),
        }


# ============================================================================
# STDIO PROTOCOL (MCP Communication)
# ============================================================================

def main():
    """Run MCP server over stdio."""
    server = MCPAgentServer()

    while True:
        try:
            line = input()
            if not line.strip():
                continue

            request = json.loads(line)
            response = server.handle_request(request)
            print(json.dumps(response))
            sys.stdout.flush()

        except json.JSONDecodeError as e:
            print(json.dumps({"error": f"JSON parse error: {e}"}))
            sys.stdout.flush()
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(json.dumps({"error": str(e)}))
            sys.stdout.flush()


if __name__ == "__main__":
    main()
