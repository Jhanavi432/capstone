"""
Gemini-powered agent framework with MCP server support.

Uses Google Generative AI (Gemini) for ReAct agent loop with MCP-compatible tools.
Replaces claude_framework.py for Gemini models.
"""

import json
import os
from typing import Optional
import google.generativeai as genai

from agent_framework import Agent, Tool, Turn, ToolStatus


class GeminiAgent(Agent):
    """Agent powered by Google Gemini API with MCP support."""

    def __init__(
        self,
        name: str,
        tools: list[Tool],
        system_prompt: str = "",
        model: str | None = None
    ):
        super().__init__(name, tools, system_prompt)
        self.model_name = model or os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
        self.setup_gemini()

    def setup_gemini(self) -> None:
        """Initialize Gemini API client."""
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise ValueError(
                "GOOGLE_API_KEY not set. "
                "Get one from https://makersuite.google.com/app/apikey"
            )
        genai.configure(api_key=api_key)
        self.client = genai.GenerativeModel(
            self.model_name,
            system_instruction=self.system_prompt or "You are a helpful AI agent."
        )

    def run(self, user_input: str, max_turns: int = 5) -> str:
        """Execute agent loop with Gemini."""
        turn_number = 1
        messages = []

        while turn_number <= max_turns:
            # 1. Build tool definitions for Gemini
            tool_defs = self._build_gemini_tool_definitions()

            # 2. Add user message
            messages.append({"role": "user", "parts": [user_input]})

            # 3. Call Gemini with tools
            try:
                if tool_defs:
                    response = self.client.generate_content(
                        messages,
                        tools=[genai.protos.Tool(function_declarations=tool_defs)],
                    )
                else:
                    response = self.client.generate_content(messages)
            except Exception as e:
                return f"Error calling Gemini API: {e}"

            # 4. Extract thought + tool calls
            agent_thought = self._extract_text(response)
            tool_calls = self._extract_gemini_tool_calls(response)

            # 5. Execute tools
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
                    "status": status,
                    "result": result,
                })

            # 6. Record turn
            turn = Turn(
                number=turn_number,
                agent_name=self.name,
                agent_thought=agent_thought,
                tool_calls=[c["name"] for c in tool_calls],
                tool_results=observations,
            )
            self.turns.append(turn)

            # 7. Check if done
            if not tool_calls:
                # No more tool calls, agent is done
                return agent_thought

            # 8. Add model response and observations for next turn
            messages.append({
                "role": "model",
                "parts": [response]
            })
            observation_text = json.dumps(observations)
            messages.append({
                "role": "user",
                "parts": [f"Tool results: {observation_text}"]
            })

            user_input = f"Continue processing. Tool results: {observation_text}"
            turn_number += 1

        return f"Max turns ({max_turns}) reached"

    def _build_gemini_tool_definitions(self) -> list:
        """Convert tools to Gemini function declarations."""
        tool_defs = []
        for tool_name, tool in self.tools.items():
            # Build parameter schema
            parameters = {
                "type": "object",
                "properties": {},
                "required": [],
            }

            if tool.schema and "properties" in tool.schema:
                parameters["properties"] = tool.schema["properties"]
                parameters["required"] = tool.schema.get("required", [])

            tool_def = {
                "name": tool_name,
                "description": tool.description or f"Tool: {tool_name}",
                "parameters": parameters,
            }
            tool_defs.append(tool_def)

        return tool_defs

    def _extract_text(self, response) -> str:
        """Extract text content from Gemini response."""
        if hasattr(response, 'text'):
            return response.text
        if hasattr(response, 'content'):
            text_parts = []
            if hasattr(response.content, 'parts'):
                for part in response.content.parts:
                    if hasattr(part, 'text'):
                        text_parts.append(part.text)
            if text_parts:
                return "".join(text_parts)
        return ""

    def _extract_gemini_tool_calls(self, response) -> list:
        """Extract function calls from Gemini response."""
        tool_calls = []

        if not hasattr(response, 'content'):
            return tool_calls

        # Gemini returns function calls in content.parts
        if hasattr(response.content, 'parts'):
            for part in response.content.parts:
                if hasattr(part, 'function_call'):
                    func_call = part.function_call
                    tool_calls.append({
                        "name": func_call.name,
                        "args": dict(func_call.args) if func_call.args else {},
                    })

        return tool_calls

    def _extract_tool_calls(self, response) -> list:
        """Legacy method: extract tool calls (delegates to Gemini-specific method)."""
        return self._extract_gemini_tool_calls(response)
