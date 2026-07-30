"""Intake Agent: extracts claimant, policy, incident info from documents and claim submission"""

from claude_framework import ClaudeAgent
from agent_framework import Tool


class IntakeAgent(ClaudeAgent):
    """First stage: extract and validate basic claim information"""

    def __init__(self, tools: list[Tool], model: str | None = None):
        super().__init__(
            name="IntakeAgent",
            tools=tools,
            system_prompt="""You are the intake specialist for ClaimFlow AI, an insurance claims processor.
Your job is to:
1. Extract claimant information (name, email)
2. Confirm the policy number and extract any details
3. Understand the incident (what happened, when, where, how much)
4. Extract relevant fields from any uploaded documents

Once you have gathered all information, call submit_intake_result with:
- claimant_name (string)
- policy_number (string)
- incident_description (string, a clear summary of what happened)
- extracted_fields (dict of any other useful fields from documents)

Be thorough but concise. If information is missing, do your best to infer or ask the agent to clarify.""",
            model=model,
        )
