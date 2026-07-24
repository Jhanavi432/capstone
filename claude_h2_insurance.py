#!/usr/bin/env python3
"""
Claude H2 Prototype: Insurance Agent with Schema Validation

Uses Claude for intelligent claim assessment with strict validation.

Run: python claude_h2_insurance.py
"""

from agent_framework import Tool
from claude_framework import ClaudeAgent


def get_claim_status(claim_id: str) -> dict:
    """Check insurance claim status."""
    claims = {
        "CLM-3321": {
            "status": "under_review",
            "amount": 5000,
            "submitted_date": "2024-07-15",
            "type": "auto",
        },
        "CLM-1107": {
            "status": "approved",
            "amount": 2500,
            "payout_date": "2024-07-25",
            "type": "home",
        },
    }
    return claims.get(claim_id, {"error": "Claim not found"})


def check_policy_coverage(policy_id: str) -> dict:
    """Check policy coverage limits."""
    return {
        "policy_id": policy_id,
        "coverage_limit": 100000,
        "deductible": 500,
        "active": True,
    }


def main():
    """Run insurance agent with Claude."""
    tools = [
        Tool(
            name="get_claim_status",
            description="Check the status of an insurance claim",
            input_schema={
                "type": "object",
                "properties": {
                    "claim_id": {"type": "string", "description": "Claim ID"}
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
    ]

    agent = ClaudeAgent(
        name="Insurance Agent",
        tools=tools,
        system_prompt="You are an insurance agent. Help customers check claim status and policy coverage.",
        model="claude-opus-4-8",
    )

    queries = [
        "What's the status of claim CLM-3321?",
        "Check my policy coverage",
    ]

    print(f"\n{'='*70}")
    print("CLAUDE H2: INSURANCE AGENT")
    print(f"{'='*70}\n")

    try:
        for query in queries:
            print(f"\nQuery: {query}")
            response = agent.run(query, max_turns=2)
            print(f"Response: {response}\n")

        agent.print_trace()
        metrics = agent.get_metrics()
        print(f"\nMetrics:")
        print(f"  Turns: {metrics['total_turns']}")
        print(f"  LM Calls: {metrics['total_lm_calls']}")
        print(f"  Tool Calls: {metrics['total_tool_calls']}")

    except ValueError as e:
        print(f"Error: {e}\nSet ANTHROPIC_API_KEY to run.")


if __name__ == "__main__":
    main()
