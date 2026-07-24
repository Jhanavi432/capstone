#!/usr/bin/env python3
"""
H3 Prototype: Banking Agent vs Pipeline Comparison

Same task (transfer money + check balance) implemented two ways:
1. ReAct Agent Loop (multi-turn reasoning)
2. Hardcoded Pipeline (explicit if-then-else)

Shows trade-offs: flexibility vs simplicity.

Run: python h3_banking.py
"""

import json
import time
from agent_framework import Tool, Agent, SimulatedLLM


# Banking tools
def get_account_balance(account_id: str) -> dict:
    """Get account balance."""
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


# Create tools
tools = [
    Tool(
        name="get_account_balance",
        description="Get account balance",
        input_schema={
            "type": "object",
            "properties": {
                "account_id": {"type": "string", "description": "Account ID"}
            },
            "required": ["account_id"],
        },
        handler=get_account_balance,
        cost_usd=0.001,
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
        cost_usd=0.01,
    ),
]


def run_agent(query: str) -> dict:
    """Run ReAct agent loop."""
    start_time = time.time()
    agent = Agent("Banking Agent", tools)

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

    from agent_framework import Turn
    turn = Turn(
        turn_number=1,
        user_input=query,
        agent_thought=thought,
        tool_calls=tool_calls,
        observations=observations,
        final_response=thought,
        lm_calls=1,
    )
    agent.log_turn(turn)

    duration = time.time() - start_time
    return {
        "approach": "Agent",
        "turns": len(agent.history),
        "lm_calls": agent.total_lm_calls,
        "tool_calls": sum(len(t.tool_calls) for t in agent.history),
        "success": all(o["status"] == "success" for obs in [o for t in agent.history for o in t.observations] for o in [obs]),
        "duration": duration,
    }


def run_pipeline(query: str) -> dict:
    """Run hardcoded pipeline."""
    start_time = time.time()

    # Hardcoded logic
    results = {}

    if "transfer" in query.lower():
        # Step 1: Transfer
        result = transfer_funds("ACC-1001", "checking", "savings", 200.0)
        results["transfer"] = result

    if "balance" in query.lower():
        # Step 2: Check balance
        result = get_account_balance("ACC-1001")
        results["balance"] = result

    duration = time.time() - start_time
    return {
        "approach": "Pipeline",
        "turns": 1,
        "lm_calls": 0,
        "tool_calls": len(results),
        "success": all(
            "error" not in v and v.get("status") != "error"
            for v in results.values()
        ),
        "duration": duration,
    }


def main():
    """Compare agent vs pipeline approaches."""
    print(f"\n{'='*70}")
    print("H3 PROTOTYPE: BANKING - AGENT VS PIPELINE")
    print(f"{'='*70}\n")

    scenarios = [
        ("Transfer $200 from checking to savings", "Transfer only"),
        ("Transfer $200 and show my balance", "Transfer + check balance"),
    ]

    results_table = []

    for query, description in scenarios:
        print(f"\n--- Scenario: {description} ---")
        print(f"Query: {query}\n")

        # Run both approaches
        agent_result = run_agent(query)
        pipeline_result = run_pipeline(query)

        results_table.append({
            "scenario": description,
            "agent": agent_result,
            "pipeline": pipeline_result,
        })

        # Print comparison
        print(f"Agent Approach:")
        print(f"  Turns: {agent_result['turns']}")
        print(f"  LM Calls: {agent_result['lm_calls']}")
        print(f"  Tool Calls: {agent_result['tool_calls']}")
        print(f"  Duration: {agent_result['duration']:.4f}s")

        print(f"\nPipeline Approach:")
        print(f"  Turns: {pipeline_result['turns']}")
        print(f"  LM Calls: {pipeline_result['lm_calls']}")
        print(f"  Tool Calls: {pipeline_result['tool_calls']}")
        print(f"  Duration: {pipeline_result['duration']:.4f}s")

    # Summary table
    print(f"\n\n{'='*70}")
    print("COMPARISON SUMMARY")
    print(f"{'='*70}\n")

    print(f"{'Scenario':<30} {'Approach':<10} {'Turns':<8} {'LM Calls':<12} {'Tool Calls':<12} {'Duration':<10}")
    print("-" * 82)

    for row in results_table:
        agent_r = row["agent"]
        pipeline_r = row["pipeline"]

        print(f"{row['scenario']:<30} {'Agent':<10} {agent_r['turns']:<8} {agent_r['lm_calls']:<12} {agent_r['tool_calls']:<12} {agent_r['duration']:<10.4f}")
        print(f"{'':30} {'Pipeline':<10} {pipeline_r['turns']:<8} {pipeline_r['lm_calls']:<12} {pipeline_r['tool_calls']:<12} {pipeline_r['duration']:<10.4f}")
        print("-" * 82)

    # Analysis
    print(f"\n{'='*70}")
    print("KEY INSIGHTS")
    print(f"{'='*70}")
    print("""
Agent Approach:
  ✓ Flexible: handles complex multi-step tasks naturally
  ✓ Reasoning: LLM thinks about what to do
  ✗ Slower: multiple LM calls
  ✗ Cost: higher token usage

Pipeline Approach:
  ✓ Efficient: direct execution, no LM overhead
  ✓ Cost: minimal tokens or cost
  ✗ Rigid: hardcoded logic, no reasoning
  ✗ Complex: difficult to maintain as flows grow
    """)


if __name__ == "__main__":
    main()
