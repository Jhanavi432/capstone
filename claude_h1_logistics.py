#!/usr/bin/env python3
"""
Claude H1 Prototype: Logistics Agent with Real Claude API

Uses Claude Opus for reasoning + Haiku for efficiency.
Same tools, real LLM responses.

Requires: ANTHROPIC_API_KEY environment variable

Run: python claude_h1_logistics.py
"""

import json
from agent_framework import Tool
from claude_framework import ClaudeAgent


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
    """Estimate delivery time for a shipment."""
    return {
        "shipment_id": shipment_id,
        "estimated_delivery": "2024-08-02",
        "confidence": "high",
        "notes": "On schedule for delivery",
    }


def main():
    """Run the logistics agent with Claude."""
    # Create tools
    tools = [
        Tool(
            name="lookup_shipment",
            description="Look up shipment status by ID",
            input_schema={
                "type": "object",
                "properties": {
                    "shipment_id": {"type": "string", "description": "Shipment ID"}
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

    # Create agent
    agent = ClaudeAgent(
        name="Logistics Agent",
        tools=tools,
        system_prompt="You are a helpful logistics agent. Track shipments and estimate delivery times.",
        model="claude-opus-4-8",
    )

    user_input = "Where is my package SHIP-8842? When will it arrive?"

    print(f"\n{'='*70}")
    print("CLAUDE H1: LOGISTICS AGENT")
    print(f"{'='*70}\n")
    print(f"Query: {user_input}\n")

    try:
        response = agent.run(user_input, max_turns=3)
        print(f"Response:\n{response}\n")

        # Print trace and metrics
        agent.print_trace()
        metrics = agent.get_metrics()
        print(f"\nMetrics:")
        print(f"  Turns: {metrics['total_turns']}")
        print(f"  LM Calls: {metrics['total_lm_calls']}")
        print(f"  Tool Calls: {metrics['total_tool_calls']}")
        print(f"  Success Rate: {metrics['success_rate']:.0%}")

    except ValueError as e:
        print(f"Error: {e}")
        print("\nSetup:")
        print("  1. Get API key from https://console.anthropic.com/keys")
        print("  2. Set environment variable:")
        print("     export ANTHROPIC_API_KEY=your_key_here")
        print("  3. Run again")


if __name__ == "__main__":
    main()
