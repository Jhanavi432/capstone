"""
Claim Orchestrator: Stages a claim through all 4 agents.
Intake → Policy Validation → Fraud Risk → Decision

Now supports both Claude and Gemini models.
"""

import json
import os
from typing import Optional
from agents.base import ClaimState, make_finalize_tool
from agents.intake_agent import IntakeAgent
from agents.policy_validation_agent import PolicyValidationAgent
from agents.fraud_risk_agent import FraudRiskAgent
from agents.decision_agent import DecisionAgent
from orchestrator.mcp_adapter import (
    MCPToolBridge,
    DOCUMENT_SERVER_TOOLS,
    DATABASE_SERVER_TOOLS,
    RAG_SERVER_TOOLS,
)
from orchestrator.audit import AuditLogger


class ClaimOrchestrator:
    """Orchestrates a claim through all processing stages using Gemini or Claude"""

    def __init__(
        self,
        mcp_bridge: Optional[MCPToolBridge] = None,
        audit_logger: Optional[AuditLogger] = None,
        model: str = None,
        model_type: str = "gemini",  # "gemini" or "claude"
    ):
        self.mcp_bridge = mcp_bridge
        self.audit_logger = audit_logger

        # Determine model and type
        if model_type == "gemini":
            self.model = model or os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
            self.model_type = "gemini"
        else:
            self.model = model or os.getenv("CLAUDE_MODEL", "claude-sonnet-5")
            self.model_type = "claude"

        print(f"🤖 Orchestrator using {self.model_type.upper()} model: {self.model}")

    def run_claim(self, claim_state: ClaimState) -> ClaimState:
        """
        Process a claim through all 4 stages.
        Returns the final claim state.
        """
        # Stage 1: Intake (extract claimant, policy, incident info)
        print(f"\n[Intake] Processing claim {claim_state.claim_number}...")
        claim_state = self._run_stage(
            stage="intake",
            claim_state=claim_state,
            agent_class=IntakeAgent,
            mcp_tools=[],  # Intake doesn't need MCP tools initially
        )

        # Stage 2: Policy Validation (check coverage)
        print(f"[Policy Validation] Reviewing policy coverage...")
        claim_state = self._run_stage(
            stage="policy_validation",
            claim_state=claim_state,
            agent_class=PolicyValidationAgent,
            mcp_tools=RAG_SERVER_TOOLS,  # Needs to search policy docs
        )

        # Stage 3: Fraud Risk Assessment
        print(f"[Fraud Risk] Assessing fraud risk...")
        claim_state = self._run_stage(
            stage="fraud_risk",
            claim_state=claim_state,
            agent_class=FraudRiskAgent,
            mcp_tools=DATABASE_SERVER_TOOLS,  # Needs claim history
        )

        # Stage 4: Final Decision
        print(f"[Decision] Making final decision...")
        claim_state = self._run_stage(
            stage="decision",
            claim_state=claim_state,
            agent_class=DecisionAgent,
            mcp_tools=[],  # Has all info from prior stages
        )

        return claim_state

    def _run_stage(
        self,
        stage: str,
        claim_state: ClaimState,
        agent_class,
        mcp_tools: list[dict],
    ) -> ClaimState:
        """
        Run a single processing stage.

        Args:
            stage: "intake" | "policy_validation" | "fraud_risk" | "decision"
            claim_state: current claim state (mutable)
            agent_class: IntakeAgent, PolicyValidationAgent, etc.
            mcp_tools: which MCP tool definitions this stage needs

        Returns:
            updated claim_state
        """
        # Build tools for this agent
        tools_list = []

        # 1. Add MCP-adapted tools (if bridge available)
        if self.mcp_bridge:
            for tool_def in mcp_tools:
                mcp_tools_adapted = self.mcp_bridge.build_tools_from_server(
                    server_name="rag-server" if "search_policy" in tool_def.get("name", "") else "database-server",
                    tool_definitions=[tool_def],
                )
                tools_list.extend(mcp_tools_adapted)

        # 2. Add the finalize tool for this stage
        finalize_tool = make_finalize_tool(
            stage=stage,
            claim_state=claim_state,
            audit_logger=self.audit_logger,
        )
        tools_list.append(finalize_tool)

        # 3. Convert to dict keyed by tool name (for Agent class)
        tools_dict = {tool.name: tool for tool in tools_list}

        # 4. Instantiate agent
        agent = agent_class(tools=tools_list, model=self.claude_model)

        # 5. Build system context: embed claim state so agent understands current status
        context = f"""
Current Claim State:
{json.dumps(claim_state.model_dump(), indent=2)}

Process this claim through the {stage} stage.
Use the available tools to gather information and make decisions.
When ready, call the submit_{stage}_result tool with your findings.
"""

        # 6. Run the agent
        final_response = agent.run(context, max_turns=5)

        # 7. Log the agent's turns
        if self.audit_logger:
            for turn in agent.history:
                self.audit_logger.log_turn(
                    claim_id=claim_state.claim_id,
                    agent_name=agent.name,
                    turn=turn,
                )

        print(f"  {agent.name} completed. Metrics: {agent.get_metrics()}")

        return claim_state
