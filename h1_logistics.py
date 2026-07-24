#!/usr/bin/env python3
"""
H1 Prototype: Logistics Agent with Detailed Loop Tracing

Demonstrates every perceive → reason → act → observe turn on a shipment query.
Uses simulated LLM (no API key needed).

Run: python h1_logistics.py
"""

import json
from agent_framework import Tool, Agent, SimulatedLLM, ToolStatus


# Define tools
def lookup_shipment(shipment_id: str) -> dict:
    """Look up real-time shipment status."""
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
    """Estimate delivery time."""
    return {
        "shipment_id": shipment_id,
        "estimated_delivery": "2024-08-02",
        "confidence": "high",
        "notes": "On schedule for delivery"
    }


# Create tools
tools = [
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
]


def main():
    """Run the logistics agent with detailed tracing."""
    agent = Agent(
        name="Logistics Agent",
        tools=tools,
        system_prompt="You are a helpful logistics agent that tracks packages."
    )

    # User query
    user_input = 'Where is my package #SHIP-8842? When will it arrive?'

    print(f"\n{'='*70}")
    print(f"H1 PROTOTYPE: LOGISTICS - AGENT LOOP TRACING")
    print(f"{'='*70}\n")
    print(f"User Query: {user_input}\n")

    # Simulate agent loop
    llm = SimulatedLLM()
    turn_number = 1

    while turn_number <= 3:
        # 1. PERCEIVE & REASON
        thought, tool_calls = llm.evaluate(user_input, tools)

        # 2. ACT - Execute tools
        observations = []
        for call in tool_calls:
            tool_name = call["name"]
            args = call.get("args", {})

            if tool_name not in agent.tools:
                observations.append({
                    "tool": tool_name,
                    "status": "error",
                    "result": f"Tool not found",
                })
                continue

            status, result = agent.tools[tool_name].execute(args)
            observations.append({
                "tool": tool_name,
                "status": status.value,
                "result": result,
            })

        # 3. LOG TURN
        from agent_framework import Turn
        turn = Turn(
            turn_number=turn_number,
            user_input=user_input if turn_number == 1 else "[continued]",
            agent_thought=thought,
            tool_calls=tool_calls,
            observations=observations,
            final_response=thought,
            lm_calls=1,
        )
        agent.log_turn(turn)

        # Print turn details
        print(f"Turn {turn_number}:")
        print(f"  Thought: {thought}")
        if tool_calls:
            for call in tool_calls:
                print(f"  Tool Call: {call['name']}({json.dumps(call['args'])})")
        for obs in observations:
            print(f"    → {obs['tool']}: {obs['status']}")
            if obs['status'] == 'success':
                print(f"       {json.dumps(obs['result'], indent=6)}")
        print()

        # Check termination
        if not tool_calls:
            break

        turn_number += 1
        user_input = "Continue with any remaining tasks"

    # Print full trace
    print(f"\n{'='*70}")
    print("FULL AGENT TRACE")
    print(f"{'='*70}\n")
    agent.print_trace()

    # Print metrics
    metrics = agent.get_metrics()
    print(f"\n{'='*70}")
    print("METRICS")
    print(f"{'='*70}")
    print(f"Total Turns: {metrics['total_turns']}")
    print(f"Total LM Calls: {metrics['total_lm_calls']}")
    print(f"Total Tool Calls: {metrics['total_tool_calls']}")
    print(f"Success Rate: {metrics['success_rate']:.0%}")


if __name__ == "__main__":
    main()
