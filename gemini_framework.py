"""
Gemini-powered agent framework using google-generativeai.

This extends the base framework with real LLM capabilities using Google Gemini.
"""

import json
import os
from typing import Optional
import google.generativeai as genai

from agent_framework import Agent, Tool, Turn, ToolStatus


class GeminiAgent(Agent):
    """Agent powered by Google Gemini's function calling."""

    def __init__(self, name: str, tools: list[Tool], system_prompt: str = "", model: str = "gemini-2.0-flash"):
        super().__init__(name, tools, system_prompt)
        self.model_name = model
        self.setup_gemini()

    def setup_gemini(self) -> None:
        """Initialize Gemini API."""
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError(
                "GEMINI_API_KEY not set. "
                "Get one from https://aistudio.google.com/app/apikeys"
            )
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel(
            self.model_name,
            system_instruction=self.system_prompt or "You are a helpful AI agent.",
        )

    def run(self, user_input: str, max_turns: int = 5) -> str:
        """Execute agent loop: perceive → reason → act → observe → repeat."""
        turn_number = 1
        conversation_history = []

        while turn_number <= max_turns:
            # Step 1: Send user input + tool definitions to Gemini
            tool_defs = self._build_tool_definitions()
            messages = conversation_history + [
                {"role": "user", "parts": [{"text": user_input}]}
            ]

            response = self.model.generate_content(
                messages,
                tools=tool_defs,
            )

            # Step 2: Parse Gemini's response (thought + tool calls)
            agent_thought = self._extract_text(response)
            tool_calls = self._extract_tool_calls(response)

            # Step 3: Execute tools
            observations = []
            for call in tool_calls:
                tool_name = call["name"]
                args = call.get("args", {})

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

            # Step 4: Log turn
            turn = Turn(
                turn_number=turn_number,
                user_input=user_input if turn_number == 1 else "[continued]",
                agent_thought=agent_thought,
                tool_calls=tool_calls,
                observations=observations,
                final_response=agent_thought,  # Simplified; could be enhanced
                lm_calls=1,
                total_tokens=self._estimate_tokens(messages, response),
            )
            self.log_turn(turn)

            # Step 5: Break if no tool calls (task complete) or max turns reached
            if not tool_calls or turn_number >= max_turns:
                final_response = agent_thought
                if observations:
                    final_response += f"\n\nResults:\n{json.dumps(observations, indent=2)}"
                return final_response

            # Step 6: Add assistant response to history for next turn
            conversation_history.append({"role": "user", "parts": [{"text": user_input}]})
            conversation_history.append({"role": "model", "parts": response.parts})

            # Add observations to context for next turn
            obs_text = json.dumps(observations, indent=2)
            conversation_history.append({
                "role": "user",
                "parts": [{"text": f"Tool results:\n{obs_text}"}]
            })

            turn_number += 1
            user_input = "Continue with the task, using the results above."

        return "Max turns reached."

    def _build_tool_definitions(self) -> list[dict]:
        """Convert Tool objects to Gemini function definitions."""
        tools_def = {
            "function_declarations": [
                {
                    "name": tool.name,
                    "description": tool.description,
                    "parameters": {
                        "type": "OBJECT",
                        "properties": tool.input_schema.get("properties", {}),
                        "required": tool.input_schema.get("required", []),
                    },
                }
                for tool in self.tools.values()
            ]
        }
        return [tools_def]

    def _extract_text(self, response) -> str:
        """Extract plain text from Gemini response."""
        if response.parts:
            for part in response.parts:
                if hasattr(part, 'text'):
                    return part.text
        return "No response text"

    def _extract_tool_calls(self, response) -> list[dict]:
        """Extract function calls from Gemini response."""
        tool_calls = []
        if response.parts:
            for part in response.parts:
                if hasattr(part, 'function_call'):
                    call = part.function_call
                    tool_calls.append({
                        "name": call.name,
                        "args": dict(call.args),
                    })
        return tool_calls

    def _estimate_tokens(self, messages: list, response) -> int:
        """Rough token estimation (Gemini doesn't expose token counts directly)."""
        # Simplified: count words * 1.3 (rough LLM token estimate)
        text_len = sum(len(str(m)) for m in messages)
        return int(text_len / 4 * 1.3)


def query(user_input: str, tools: list[Tool], system_prompt: str = "") -> str:
    """Convenience function: single-turn agent query."""
    agent = GeminiAgent("Agent", tools, system_prompt)
    return agent.run(user_input, max_turns=1)
