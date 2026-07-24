#!/usr/bin/env python3
"""
Streamlit UI for Agent Prototypes

Interactive web interface to run agents, view traces, and see metrics.

Install: pip install streamlit
Run: streamlit run streamlit_ui.py
"""

import streamlit as st
import json
from typing import Optional
from agent_framework import Tool, Agent, SimulatedLLM

# Page config
st.set_page_config(
    page_title="AI Agent Explorer",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ============================================================================
# AGENT DEFINITIONS (Same as prototypes)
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


# Agent definitions
AGENTS = {
    "Logistics": {
        "description": "Track shipments and delivery estimates",
        "tools": [
            Tool(
                name="lookup_shipment",
                description="Look up shipment status",
                input_schema={
                    "type": "object",
                    "properties": {
                        "shipment_id": {"type": "string"}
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
                        "shipment_id": {"type": "string"}
                    },
                    "required": ["shipment_id"],
                },
                handler=get_estimated_delivery,
            ),
        ],
    },
    "Insurance": {
        "description": "Check claims and policy coverage",
        "tools": [
            Tool(
                name="get_claim_status",
                description="Check claim status",
                input_schema={
                    "type": "object",
                    "properties": {
                        "claim_id": {"type": "string"}
                    },
                    "required": ["claim_id"],
                },
                handler=get_claim_status,
            ),
            Tool(
                name="check_policy_coverage",
                description="Check policy coverage",
                input_schema={
                    "type": "object",
                    "properties": {
                        "policy_id": {"type": "string"}
                    },
                    "required": ["policy_id"],
                },
                handler=check_policy_coverage,
            ),
        ],
    },
    "Banking": {
        "description": "Manage accounts and transfers",
        "tools": [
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
                description="Transfer funds",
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
        ],
    },
}

# ============================================================================
# STREAMLIT UI
# ============================================================================

def render_trace_viewer(agent: Agent) -> None:
    """Display agent trace in a readable format."""
    if not agent.history:
        st.info("No turns yet. Run a query to see the trace.")
        return

    for turn in agent.history:
        with st.expander(f"Turn {turn.turn_number}: {turn.user_input[:50]}...", expanded=False):
            # Thought
            st.markdown("**🧠 Agent Thought:**")
            st.info(turn.agent_thought)

            # Tool calls
            if turn.tool_calls:
                st.markdown("**🔧 Tool Calls:**")
                for call in turn.tool_calls:
                    with st.container(border=True):
                        st.code(f"{call['name']}({json.dumps(call['args'])})", language="python")

                # Observations
                st.markdown("**📊 Results:**")
                for obs in turn.observations:
                    status = "✅" if obs["status"] == "success" else "❌"
                    st.markdown(f"{status} **{obs['tool']}**: {obs['status']}")
                    if obs["status"] == "success":
                        st.json(obs["result"])
                    else:
                        st.error(f"Error: {obs['result']}")

            # Response
            st.markdown("**💬 Response:**")
            st.success(turn.final_response)


def render_metrics(agent: Agent) -> None:
    """Display agent metrics as cards."""
    metrics = agent.get_metrics()

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Turns", metrics["total_turns"])

    with col2:
        st.metric("LM Calls", metrics["total_lm_calls"])

    with col3:
        st.metric("Tool Calls", metrics["total_tool_calls"])

    with col4:
        st.metric("Success Rate", f"{metrics['success_rate']:.0%}")


def main():
    # Header
    st.title("🤖 AI Agent Explorer")
    st.markdown("Interactive interface to run agents and view their reasoning process.")

    # Sidebar
    with st.sidebar:
        st.header("⚙️ Configuration")

        # Agent selection
        agent_name = st.selectbox(
            "Select Agent",
            list(AGENTS.keys()),
            help="Choose which agent to run"
        )

        st.markdown(f"**{AGENTS[agent_name]['description']}**")

        # Display tools
        st.markdown("**Available Tools:**")
        for tool in AGENTS[agent_name]["tools"]:
            st.markdown(f"- `{tool.name}` – {tool.description}")

    # Main content
    col1, col2 = st.columns([2, 1])

    with col1:
        st.header("💬 Agent Chat")

        # Query input
        user_input = st.text_input(
            "Enter your query:",
            placeholder="e.g., 'Where is SHIP-8842?' or 'Transfer $200'",
            help="Ask the agent a question"
        )

        # Run button
        if st.button("🚀 Run Agent", use_container_width=True, type="primary"):
            if not user_input.strip():
                st.warning("Please enter a query.")
            else:
                with st.spinner("Running agent..."):
                    # Create agent
                    agent = Agent(
                        name=agent_name,
                        tools=AGENTS[agent_name]["tools"],
                        system_prompt=f"You are a helpful {agent_name.lower()} agent."
                    )

                    # Run with simulated LLM
                    llm = SimulatedLLM()
                    thought, tool_calls = llm.evaluate(user_input, agent.tools.values())

                    # Execute tools
                    from agent_framework import Turn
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

                    # Log turn
                    turn = Turn(
                        turn_number=1,
                        user_input=user_input,
                        agent_thought=thought,
                        tool_calls=tool_calls,
                        observations=observations,
                        final_response=thought,
                    )
                    agent.log_turn(turn)

                    # Store in session
                    st.session_state.agent = agent

    # Display results if available
    if "agent" in st.session_state:
        agent = st.session_state.agent

        # Tabs for different views
        tab1, tab2 = st.tabs(["📊 Metrics", "🔍 Trace"])

        with tab1:
            st.header("Performance Metrics")
            render_metrics(agent)

        with tab2:
            st.header("Agent Trace")
            render_trace_viewer(agent)


if __name__ == "__main__":
    main()
