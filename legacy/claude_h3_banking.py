#!/usr/bin/env python3
"""
Claude H3 Prototype: Banking Agent with Multi-Turn Logic

Uses Claude Haiku for cost-efficient multi-turn conversation.
Demonstrates agent handling complex workflows.

Run: python claude_h3_banking.py
"""

from agent_framework import Tool
from claude_framework import ClaudeAgent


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


def main():
    """Run banking agent with Claude Haiku."""
    tools = [
        Tool(
            name="get_account_balance",
            description="Get account balance",
            input_schema={
                "type": "object",
                "properties": {
                    "account_id": {"type": "string"}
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
                    "account_id": {"type": "string"},
                    "from_account": {"type": "string"},
                    "to_account": {"type": "string"},
                    "amount": {"type": "number"},
                },
                "required": ["account_id", "from_account", "to_account", "amount"],
            },
            handler=transfer_funds,
        ),
    ]

    agent = ClaudeAgent(
        name="Banking Agent",
        tools=tools,
        system_prompt="You are a banking agent. Help customers with transfers and account info.",
        model="claude-haiku-4-5-20251001",  # Cost-efficient
    )

    queries = [
        "Transfer $200 from checking to savings",
        "Show my current balance",
        "Transfer $500 and show my new checking balance",
    ]

    print(f"\n{'='*70}")
    print("CLAUDE H3: BANKING AGENT")
    print(f"{'='*70}\n")

    try:
        for query in queries:
            print(f"\nQuery: {query}")
            response = agent.run(query, max_turns=3)
            print(f"Response: {response}\n")
            print("-" * 70)

        agent.print_trace()
        metrics = agent.get_metrics()
        print(f"\nMetrics:")
        print(f"  Total Turns: {metrics['total_turns']}")
        print(f"  Total LM Calls: {metrics['total_lm_calls']}")
        print(f"  Total Tool Calls: {metrics['total_tool_calls']}")
        print(f"  Success Rate: {metrics['success_rate']:.0%}")

    except ValueError as e:
        print(f"Error: {e}\nSet ANTHROPIC_API_KEY to run.")


if __name__ == "__main__":
    main()
