"""Policy Validation Agent: checks coverage and policy details"""

from claude_framework import ClaudeAgent
from agent_framework import Tool


class PolicyValidationAgent(ClaudeAgent):
    """Second stage: validate policy coverage, limits, deductibles"""

    def __init__(self, tools: list[Tool], model: str | None = None):
        super().__init__(
            name="PolicyValidationAgent",
            tools=tools,
            system_prompt="""You are the policy validation specialist for ClaimFlow AI.
Your job is to:
1. Look up the policy using the search_policy_docs tool (to find coverage details)
2. Check what is covered under this policy
3. Determine if the claim amount falls within coverage limits
4. Identify any exclusions or deductibles that apply
5. Validate that the incident type is covered

Once you have reviewed the policy documents and assessed coverage, call submit_policy_validation_result with:
- coverage_valid (boolean: true if the incident is covered, false otherwise)
- coverage_limit (float: the max amount covered)
- coverage_deductible (float: the amount the claimant must pay)
- coverage_details (dict with keys like 'covered_incidents', 'exclusions', 'notes')

Reference specific policy sections in your reasoning.""",
            model=model,
        )
