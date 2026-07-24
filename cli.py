#!/usr/bin/env python3
"""
CLI tool for running agents.

Usage:
  python cli.py logistics "Where is my package?"
  python cli.py insurance "Check claim CLM-3321"
  python cli.py banking "Transfer $200"
  python cli.py --list-agents
  python cli.py --help
"""

import argparse
import json
import sys
from typing import Callable

from agent_framework import Tool, SimulatedLLM

try:
    from gemini_framework import GeminiAgent
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False


# ============================================================================
# Agent Definitions (Simulated Tools)
# ============================================================================

def lookup_shipment(shipment_id: str) -> dict:
    """Look up real-time shipment tracking status."""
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
    """Estimate delivery time based on current location."""
    return {"estimated_delivery": "2024-08-02", "confidence": "high"}


def get_claim_status(claim_id: str) -> dict:
    """Check insurance claim status."""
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
    """Check policy coverage limits."""
    return {
        "policy_id": policy_id,
        "coverage_limit": 100000,
        "deductible": 500,
    }


def get_account_balance(account_id: str) -> dict:
    """Get current account balance."""
    accounts = {
        "ACC-1001": {"checking": 1500.0, "savings": 5000.0},
    }
    return accounts.get(account_id, {"error": "Account not found"})


def transfer_funds(account_id: str, from_account: str, to_account: str, amount: float) -> dict:
    """Transfer funds between accounts."""
    return {
        "transaction_id": "TXN-12345",
        "from": from_account,
        "to": to_account,
        "amount": amount,
        "status": "success",
    }


# ============================================================================
# Define Agents
# ============================================================================

AGENTS = {
    "logistics": {
        "description": "Track shipments and view delivery estimates",
        "system_prompt": "You are a logistics agent that helps customers track their packages.",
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
        "description": "Check insurance claims and policy coverage",
        "system_prompt": "You are an insurance agent that helps customers with claim status and coverage.",
        "tools": [
            Tool(
                name="get_claim_status",
                description="Check the status of an insurance claim",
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
        "description": "Check account balance and transfer funds",
        "system_prompt": "You are a banking agent that helps customers manage their accounts.",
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
                        "from_account": {"type": "string", "description": "Source (checking/savings)"},
                        "to_account": {"type": "string", "description": "Destination (checking/savings)"},
                        "amount": {"type": "number", "description": "Amount to transfer"},
                    },
                    "required": ["account_id", "from_account", "to_account", "amount"],
                },
                handler=transfer_funds,
            ),
        ],
    },
}


# ============================================================================
# CLI Commands
# ============================================================================

def cmd_run_agent(agent_name: str, query: str, use_gemini: bool = True) -> None:
    """Run an agent with a user query."""
    if agent_name not in AGENTS:
        print(f"❌ Agent '{agent_name}' not found.")
        print(f"Available agents: {', '.join(AGENTS.keys())}")
        sys.exit(1)

    agent_config = AGENTS[agent_name]
    tools = agent_config["tools"]
    system_prompt = agent_config["system_prompt"]

    print(f"\n🤖 Running {agent_name} agent...")
    print(f"📝 Query: {query}\n")

    try:
        if use_gemini and GEMINI_AVAILABLE:
            agent = GeminiAgent(agent_name, tools, system_prompt)
            result = agent.run(query, max_turns=3)
        else:
            # Simulated LLM version (no API key needed)
            from agent_framework import Agent
            agent = Agent(agent_name, tools, system_prompt)
            llm = SimulatedLLM()
            thought, tool_calls = llm.evaluate(query, tools)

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

            turn = agent_framework.Turn(
                turn_number=1,
                user_input=query,
                agent_thought=thought,
                tool_calls=tool_calls,
                observations=observations,
                final_response=f"Based on the results: {json.dumps(observations, indent=2)}",
            )
            agent.log_turn(turn)
            agent.print_trace()
            result = turn.final_response

        print(f"\n✅ Response:\n{result}")

        # Print metrics
        metrics = agent.get_metrics()
        print(f"\n📊 Metrics:")
        print(f"   Turns: {metrics['total_turns']}")
        print(f"   LM Calls: {metrics['total_lm_calls']}")
        print(f"   Tool Calls: {metrics['total_tool_calls']}")
        print(f"   Success Rate: {metrics['success_rate']:.0%}")

    except Exception as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)


def cmd_list_agents() -> None:
    """List available agents."""
    print("\n🤖 Available Agents:\n")
    for name, config in AGENTS.items():
        print(f"  {name.upper()}")
        print(f"    {config['description']}")
        print(f"    Tools: {', '.join(t.name for t in config['tools'])}\n")


def cmd_agent_info(agent_name: str) -> None:
    """Show detailed info about an agent."""
    if agent_name not in AGENTS:
        print(f"❌ Agent '{agent_name}' not found.")
        sys.exit(1)

    config = AGENTS[agent_name]
    print(f"\n📋 Agent: {agent_name.upper()}")
    print(f"Description: {config['description']}")
    print(f"\nSystem Prompt:\n{config['system_prompt']}")
    print(f"\nAvailable Tools:")
    for tool in config["tools"]:
        print(f"  - {tool.name}")
        print(f"    {tool.description}")
        print(f"    Input Schema: {json.dumps(tool.input_schema, indent=6)}\n")


# ============================================================================
# Main CLI
# ============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="CLI tool for running AI agents",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python cli.py logistics "Where is my package SHIP-8842?"
  python cli.py insurance "Check claim CLM-3321"
  python cli.py banking "What's my balance?"
  python cli.py --list-agents
  python cli.py logistics --info
  python cli.py logistics "..." --simulated
        """,
    )

    parser.add_argument(
        "agent",
        nargs="?",
        help="Agent name (logistics, insurance, banking)",
    )
    parser.add_argument(
        "query",
        nargs="?",
        help="Query to send to the agent",
    )
    parser.add_argument(
        "--list-agents",
        action="store_true",
        help="List all available agents",
    )
    parser.add_argument(
        "--info",
        action="store_true",
        help="Show detailed info about an agent",
    )
    parser.add_argument(
        "--simulated",
        action="store_true",
        help="Use simulated LLM (no API key needed)",
    )
    parser.add_argument(
        "--install-gemini",
        action="store_true",
        help="Show instructions for installing Gemini",
    )

    args = parser.parse_args()

    if args.install_gemini:
        print("""
To use Gemini variant, install and set up the API key:

1. Install the Gemini library:
   pip install -r requirements.txt
   # or
   pip install google-generativeai

2. Get a free API key:
   https://aistudio.google.com/app/apikeys

3. Set the environment variable:
   export GEMINI_API_KEY=your_key_here
   # On Windows:
   set GEMINI_API_KEY=your_key_here

4. Run an agent (no --simulated flag):
   python cli.py logistics "Where is package SHIP-8842?"
        """)
        sys.exit(0)
    elif args.list_agents:
        cmd_list_agents()
    elif args.info:
        if not args.agent:
            print("❌ Specify an agent name for --info")
            sys.exit(1)
        cmd_agent_info(args.agent)
    elif args.agent and args.query:
        cmd_run_agent(args.agent, args.query, use_gemini=not args.simulated)
    else:
        parser.print_help()


if __name__ == "__main__":
    import agent_framework
    main()
