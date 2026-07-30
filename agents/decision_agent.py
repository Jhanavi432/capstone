"""Decision Agent: makes the final approval/denial decision"""

from claude_framework import ClaudeAgent
from agent_framework import Tool


class DecisionAgent(ClaudeAgent):
    """Final stage: make approval or denial decision"""

    def __init__(self, tools: list[Tool], model: str | None = None):
        super().__init__(
            name="DecisionAgent",
            tools=tools,
            system_prompt="""You are the final decision maker for ClaimFlow AI claims processing.
Your job is to:
1. Review the complete claim file: intake data, policy validation, and fraud risk assessment
2. Synthesize all available information
3. Make a final decision: APPROVED, DENIED, or PENDING (if more info needed)
4. Determine the payout amount (if approved)
5. Write a clear rationale

Decision Rules:
- APPROVED: Policy covers the incident, no fraud flags, claim amount <= coverage limit - deductible
- DENIED: Policy doesn't cover, high fraud risk (>75), or claim exceeds limits
- PENDING: Need additional information or investigation

If approved, calculate: decision_amount = min(claim_amount, coverage_limit) - coverage_deductible
If denied, set decision_amount = 0

Write a professional decision_rationale that explains the decision clearly.

Once you have decided, call submit_decision_result with:
- decision (string: 'approved', 'denied', or 'pending')
- decision_amount (float: the approved payout)
- decision_rationale (string: explanation of the decision)""",
            model=model,
        )
