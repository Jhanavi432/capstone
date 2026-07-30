"""
Claude-powered agent framework with MCP server support.

Uses Claude API for ReAct agent loop with MCP-compatible tools.
"""

import json
import os
from typing import Optional
import anthropic

from agent_framework import Agent, Tool, Turn, ToolStatus


class ClaudeAgent(Agent):
    """Agent powered by Claude API with MCP support."""

    def __init__(
        self,
        name: str,
        tools: list[Tool],
        system_prompt: str = "",
        model: str | None = None
    ):
        super().__init__(name, tools, system_prompt)
        self.model_name = model or os.getenv("CLAUDE_MODEL", "claude-sonnet-5")
        self.setup_claude()

    def setup_claude(self) -> None:
        """Initialize Claude API client."""
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError(
                "ANTHROPIC_API_KEY not set. "
                "Get one from https://console.anthropic.com/keys"
            )
        self.client = anthropic.Anthropic(api_key=api_key)

    def run(self, user_input: str, max_turns: int = 5) -> str:
        """Execute agent loop with Claude."""
        turn_number = 1
        messages = []

        while turn_number <= max_turns:
            # 1. Format prompt with tools
            system = self.system_prompt or "You are a helpful AI agent."
            tool_defs = self._build_tool_definitions()

            # Add user message
            messages.append({"role": "user", "content": user_input})

            # 2. Call Claude with tools
            response = self.client.messages.create(
                model=self.model_name,
                max_tokens=4096,
                system=system,
                tools=tool_defs,
                messages=messages,
            )

            # 3. Extract thought + tool calls
            agent_thought = self._extract_text(response)
            tool_calls = self._extract_tool_calls(response)

            # 4. Execute tools
            observations = []
            for call in tool_calls:
                tool_name = call["name"]
                args = call.get("input", {})

                if tool_name not in self.tools:
                    observations.append({
                        "tool": tool_name,
                        "status": "error",
                        "result": f"Tool '{tool_name}' not found",
                    })
                    continue

                status, result = self.tools[tool_name].execute(args)
                observations.append({
                    "tool": tool_name,
                    "status": status.value,
                    "result": result,
                })

            # 5. Log turn
            turn = Turn(
                turn_number=turn_number,
                user_input=user_input if turn_number == 1 else "[continued]",
                agent_thought=agent_thought,
                tool_calls=tool_calls,
                observations=observations,
                final_response=agent_thought,
                lm_calls=1,
                total_tokens=response.usage.output_tokens,
            )
            self.log_turn(turn)

            # 6. Check termination
            if not tool_calls or turn_number >= max_turns:
                final_response = agent_thought
                if observations:
                    final_response += f"\n\nResults:\n{json.dumps(observations, indent=2)}"
                return final_response

            # 7. Add assistant response + tool results to history
            messages.append({"role": "assistant", "content": response.content})

            # Add tool results
            tool_results = []
            for obs in observations:
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": obs.get("tool_use_id", obs["tool"]),
                    "content": json.dumps(obs["result"]),
                })
            messages.append({"role": "user", "content": tool_results})

            turn_number += 1
            user_input = "Continue with the task, using the results above."

        return "Max turns reached."

    def _build_tool_definitions(self) -> list[dict]:
        """Convert Tool objects to Claude tool format."""
        tools = []
        for tool in self.tools.values():
            tools.append({
                "name": tool.name,
                "description": tool.description,
                "input_schema": {
                    "type": "object",
                    "properties": tool.input_schema.get("properties", {}),
                    "required": tool.input_schema.get("required", []),
                },
            })
        return tools

    def _extract_text(self, response) -> str:
        """Extract text from Claude response."""
        for block in response.content:
            if hasattr(block, 'text'):
                return block.text
        return "No response text"

    def _extract_tool_calls(self, response) -> list[dict]:
        """Extract tool calls from Claude response."""
        tool_calls = []
        for block in response.content:
            if block.type == "tool_use":
                tool_calls.append({
                    "name": block.name,
                    "input": block.input,
                    "tool_use_id": block.id,
                })
        return tool_calls


def query(user_input: str, tools: list[Tool], system_prompt: str = "", model: str | None = None) -> str:
    """Convenience function: single-turn agent query."""
    agent = ClaudeAgent("Agent", tools, system_prompt, model)
    return agent.run(user_input, max_turns=1)
