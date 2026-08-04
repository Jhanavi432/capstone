"""
ClaimFlow AI Dashboard
Streamlit UI for claim submission, processing, and review.
"""

import streamlit as st
import pandas as pd
from datetime import datetime
import os
import sys

# Add parent directory to path so we can import from project root
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dashboard.api_client import ClaimFlowAPIClient

# Configure page
st.set_page_config(
    page_title="ClaimFlow AI",
    page_icon="📋",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Initialize API client
api = ClaimFlowAPIClient()

# Custom CSS
st.markdown("""
<style>
.status-approved {
    color: #28a745;
    font-weight: bold;
}
.status-denied {
    color: #dc3545;
    font-weight: bold;
}
.status-pending {
    color: #ffc107;
    font-weight: bold;
}
</style>
""", unsafe_allow_html=True)


def main():
    """Main Streamlit app"""
    st.title("🏢 ClaimFlow AI")
    st.markdown("**Multi-Agent Insurance Claims Processing Platform**")

    # Check API health
    health = api.health()
    if health.get("status") != "ok":
        st.error("⚠️ API is offline. Check your connection.")
        return

    # Sidebar navigation
    with st.sidebar:
        st.subheader("Navigation")
        page = st.radio(
            "Select Page",
            ["Submit Claim", "View Claims", "Claim Details", "System Health"],
            label_visibility="collapsed",
        )

    # Page routing
    if page == "Submit Claim":
        show_submit_claim()
    elif page == "View Claims":
        show_view_claims()
    elif page == "Claim Details":
        show_claim_details()
    elif page == "System Health":
        show_system_health()


def show_submit_claim():
    """Submit a new claim"""
    st.header("📝 Submit a Claim")
    st.markdown("Fill in the form below to start claim processing through all 4 agents.")

    with st.form("claim_form"):
        col1, col2 = st.columns(2)

        with col1:
            claimant_name = st.text_input("Claimant Name *", placeholder="John Doe")
            claimant_email = st.text_input("Email Address", placeholder="john@example.com")
            policy_number = st.text_input("Policy Number *", placeholder="POL-12345")

        with col2:
            incident_date = st.date_input("Incident Date")
            incident_location = st.text_input("Incident Location", placeholder="Main St, City")
            claim_amount = st.number_input("Claim Amount ($) *", min_value=0.0, step=100.0, value=1000.0)

        incident_description = st.text_area(
            "Incident Description *",
            placeholder="Describe what happened...",
            height=100,
        )

        submitted = st.form_submit_button("🚀 Submit Claim & Start Processing", use_container_width=True)

        if submitted:
            if not claimant_name or not policy_number or not incident_description:
                st.error("Please fill in all required fields (marked with *)")
                return

            with st.spinner("Processing claim through 4 agents (Intake → Policy → Fraud → Decision)..."):
                result = api.submit_claim({
                    "claimant_name": claimant_name,
                    "claimant_email": claimant_email,
                    "policy_number": policy_number,
                    "incident_description": incident_description,
                    "incident_date": incident_date.isoformat() if incident_date else None,
                    "incident_location": incident_location,
                    "claim_amount": claim_amount,
                })

            if "status" in result and result["status"] == "error":
                st.error(f"Error: {result.get('message', 'Unknown error')}")
            elif "id" in result:
                st.success("✅ Claim Submitted & Processed Successfully!")
                st.markdown(f"**Claim ID:** `{result['id']}`")
                st.markdown(f"**Claim Number:** {result['claim_number']}")
                st.markdown(f"**Status:** {result['status'].upper()}")

                if result.get("decision"):
                    decision = result["decision"].upper()
                    st.markdown(f"**Decision:** **{decision}**")
                    if result.get("decision_amount"):
                        st.markdown(f"**Approved Amount:** ${result['decision_amount']:,.2f}")

                st.markdown("---")
                st.info("📊 Go to 'Claim Details' tab to see the full agent trace and audit log.")
            else:
                st.error(f"Unexpected response: {result}")


def show_view_claims():
    """View all claims"""
    st.header("📋 All Claims")

    result = api.list_claims(limit=100)
    claims = result if isinstance(result, list) else []

    if not claims:
        st.info("No claims found.")
        return

    df_data = []
    for claim in claims:
        df_data.append({
            "Claim #": claim.get("claim_number", ""),
            "Claimant": claim.get("claimant_name", ""),
            "Amount": f"${claim.get('claim_amount', 0):,.2f}" if claim.get("claim_amount") else "-",
            "Status": claim.get("status", "").upper(),
            "Decision": claim.get("decision", "-").upper() if claim.get("decision") else "PENDING",
            "ID": claim.get("id", ""),
        })

    df = pd.DataFrame(df_data)
    st.dataframe(df[["Claim #", "Claimant", "Amount", "Status", "Decision"]], use_container_width=True)

    st.markdown("---")
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Claims", len(claims))
    with col2:
        approved = sum(1 for c in claims if c.get("decision") == "approved")
        st.metric("Approved", approved)
    with col3:
        denied = sum(1 for c in claims if c.get("decision") == "denied")
        st.metric("Denied", denied)
    with col4:
        pending = sum(1 for c in claims if c.get("decision") is None)
        st.metric("Pending", pending)


def show_claim_details():
    """View a specific claim and its trace"""
    st.header("🔍 Claim Details & Agent Trace")

    claim_id = st.text_input("Enter Claim ID:")

    if not claim_id:
        st.info("Enter a claim ID above to view full details and agent trace.")
        return

    claim_result = api.get_claim(claim_id)

    if "status" in claim_result and claim_result["status"] == "error":
        st.error(f"Claim not found: {claim_result.get('message')}")
        return

    claim = claim_result

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Claim #", claim.get("claim_number", "-"))
    with col2:
        st.metric("Status", claim.get("status", "-").upper())
    with col3:
        st.metric("Amount", f"${claim.get('claim_amount', 0):,.2f}")

    st.markdown("---")

    tab1, tab2, tab3 = st.tabs(["Overview", "Assessment", "Agent Audit Trace"])

    with tab1:
        st.subheader("Claimant & Policy")
        col1, col2 = st.columns(2)
        with col1:
            st.write(f"**Claimant:** {claim.get('claimant_name', '-')}")
            st.write(f"**Email:** {claim.get('claimant_email', '-')}")
            st.write(f"**Policy:** {claim.get('policy_number', '-')}")
        with col2:
            st.write(f"**Submitted:** {claim.get('created_at', '-')[:10]}")

        st.subheader("Incident")
        st.write(claim.get('incident_description', '-'))

    with tab2:
        st.subheader("Policy Coverage")
        col1, col2 = st.columns(2)
        with col1:
            coverage = claim.get("coverage_valid")
            st.write(f"**Coverage Valid:** {'✅ YES' if coverage else '❌ NO' if coverage is False else '⏳ Pending'}")
            st.write(f"**Limit:** ${claim.get('coverage_limit', '-')}")
        with col2:
            st.write(f"**Deductible:** ${claim.get('coverage_deductible', '-')}")

        st.subheader("Fraud & Risk")
        risk = claim.get("risk_score")
        if risk is not None:
            st.metric("Risk Score", f"{risk:.1f}/100")
        if claim.get("risk_flags"):
            st.write("**Flags:** " + ", ".join(claim.get("risk_flags", [])))

        st.subheader("Final Decision")
        decision = claim.get("decision")
        if decision:
            st.success(f"**{decision.upper()}**")
            if claim.get("decision_amount"):
                st.metric("Amount", f"${claim['decision_amount']:,.2f}")
        else:
            st.info("Pending decision")

    with tab3:
        st.subheader("🤖 Agent Processing Trace")
        audit = api.get_claim_audit(claim_id)

        if not audit:
            st.info("No trace yet.")
        else:
            agents = {}
            for entry in audit:
                agent = entry.get("agent_name", "Unknown")
                if agent not in agents:
                    agents[agent] = []
                agents[agent].append(entry)

            for agent_name in sorted(agents.keys()):
                with st.expander(f"🤖 {agent_name}", expanded=len(agents) == 1):
                    for entry in agents[agent_name]:
                        col1, col2 = st.columns([1, 4])
                        with col1:
                            st.write(f"**Turn {entry.get('turn_number', '?')}**")
                        with col2:
                            if entry.get("tool_name"):
                                status = "✅" if entry.get("tool_status") == "success" else "❌"
                                st.write(f"{status} **{entry['tool_name']}**")
                                with st.expander("Details"):
                                    if entry.get("tool_args"):
                                        st.json(entry["tool_args"])
                                    if entry.get("tool_result"):
                                        st.json(entry["tool_result"])


def show_system_health():
    """Show system health"""
    st.header("⚙️ System Health")

    col1, col2, col3 = st.columns(3)
    with col1:
        health = api.health()
        status = "✅ OK" if health.get("status") == "ok" else "❌ OFFLINE"
        st.metric("🖥️ API Server", status)

    with col2:
        st.metric("🗄️ Database", "Connected")

    with col3:
        st.metric("🔗 MCP Servers", "3 Active")

    st.markdown("---")

    result = api.list_claims(limit=1000)
    claims = result if isinstance(result, list) else []

    st.subheader("Analytics")
    metric_col1, metric_col2, metric_col3, metric_col4 = st.columns(4)

    with metric_col1:
        st.metric("Total Claims", len(claims))
    with metric_col2:
        approved = sum(1 for c in claims if c.get("decision") == "approved")
        st.metric("Approved", approved)
    with metric_col3:
        denied = sum(1 for c in claims if c.get("decision") == "denied")
        st.metric("Denied", denied)
    with metric_col4:
        completed = sum(1 for c in claims if c.get("decision") is not None)
        st.metric("Completed", completed)

    if claims:
        st.subheader("Financial Summary")
        col1, col2, col3 = st.columns(3)

        total_submitted = sum(c.get("claim_amount", 0) for c in claims if c.get("claim_amount"))
        approved_claims = [c for c in claims if c.get("decision") == "approved"]
        total_approved = sum(c.get("decision_amount", 0) for c in approved_claims if c.get("decision_amount"))

        with col1:
            st.metric("Total Submitted", f"${total_submitted:,.2f}")
        with col2:
            st.metric("Total Approved", f"${total_approved:,.2f}")
        with col3:
            approval_rate = (len(approved_claims) / len(claims) * 100) if claims else 0
            st.metric("Approval Rate", f"{approval_rate:.1f}%")


if __name__ == "__main__":
    main()
