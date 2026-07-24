# Learning Guide: Building End-to-End AI Agents

Welcome! This guide explains the architecture and concepts behind the agent system.

---

## 1. What is an Agent?

An **agent** is an autonomous program that:
1. **Perceives** a user request
2. **Reasons** about what to do (using an LLM)
3. **Acts** by calling tools (functions)
4. **Observes** the results
5. **Repeats** until the task is complete

```
User Input → [LLM thinks] → [Calls Tools] → [Sees Results] → [Responds]
```

This is called the **ReAct loop** (Reason + Act).

---

## 2. Core Components

### A. Tools (Functions the Agent Can Call)

A **Tool** is a function the agent can execute. Define it with:
- **name**: identifier (e.g., "lookup_shipment")
- **description**: what it does
- **input_schema**: JSON Schema validation
- **handler**: the actual Python function

```python
Tool(
    name="lookup_shipment",
    description="Look up shipment status by ID",
    input_schema={
        "type": "object",
        "properties": {
            "shipment_id": {"type": "string"}
        },
        "required": ["shipment_id"],
    },
    handler=lookup_shipment,  # Python function
)
```

**Why validation?** Prevents agent from calling with wrong types (e.g., `amount="abc"` instead of `amount=50.0`).

### B. The Agent

An **Agent** holds:
- Tools it can use
- Conversation history (turns)
- Metrics (LM calls, tokens, success rate)

```python
agent = GeminiAgent(
    name="logistics",
    tools=[lookup_shipment_tool, get_delivery_tool],
    system_prompt="You help customers track packages",
)
result = agent.run("Where is my package?", max_turns=3)
```

### C. Turns (Each Perceive→Act Cycle)

A **Turn** records:
- User input
- Agent's reasoning (thought)
- Tools called + arguments
- Tool results (observations)
- Final response

Track turns to:
- Debug agent behavior
- Count LM calls
- Measure success rate

---

## 3. How the LLM Works

### Gemini Function Calling

When you chat with Gemini:

```
1. You send: "Where is my package SHIP-8842?"
            + available tools (with schemas)

2. Gemini responds: "I should call lookup_shipment with SHIP-8842"

3. You execute: lookup_shipment(shipment_id="SHIP-8842")
               → Returns: {"status": "in_transit", ...}

4. You send back: "Here are the results: {...}"

5. Gemini responds: "Your package is in Chicago and arriving Aug 2"
```

**Key insight:** The LLM never directly accesses your database or APIs. It *decides which tool to call*, then you execute it.

### JSON Schema Validation

Gemini understands the schema you provide:

```json
{
  "type": "object",
  "properties": {
    "shipment_id": {"type": "string"},
    "priority": {"type": "boolean"}
  },
  "required": ["shipment_id"]
}
```

This tells Gemini:
- ✅ Call with: `lookup_shipment(shipment_id="SHIP-8842")`
- ❌ Won't call with: `lookup_shipment(shipment_id=123)` (wrong type)
- ❌ Won't call with: `lookup_shipment()` (missing required field)

---

## 4. Agent Loop Deep Dive

### Simple ReAct Loop

```python
conversation_history = []

for turn in range(max_turns):
    # 1. PERCEIVE: Send user input + tools to LLM
    response = gemini.generate_content(
        messages=conversation_history + [user_input],
        tools=[tool definitions],
    )

    # 2. REASON: Extract thought from response
    thought = response.text

    # 3. ACT: Extract tool calls from response
    tool_calls = response.tool_calls  # [{"name": "...", "args": {...}}]

    # 4. EXECUTE: Run each tool
    observations = []
    for call in tool_calls:
        result = call.handler(**call.args)
        observations.append({"tool": call.name, "result": result})

    # 5. OBSERVE: Add results to history for next turn
    conversation_history.append(("user", user_input))
    conversation_history.append(("assistant", response))
    conversation_history.append(("user", f"Results: {observations}"))

    # 6. CHECK: Stop if no more tool calls or max turns reached
    if not tool_calls:
        break
```

**Why multi-turn?** Some tasks need multiple steps:
- "Transfer $200 and show me the new balance"
  1. First turn: Call transfer_funds
  2. Second turn: Use results to call get_balance

---

## 5. Architecture Overview

```
cli.py
├─ Agent definitions (logistics, insurance, banking)
│  └─ Tools (lookup_shipment, get_claim_status, etc.)
│
├─ GeminiAgent (gemini_framework.py)
│  ├─ Manages conversation history
│  ├─ Calls Gemini API with tools
│  ├─ Parses tool calls from response
│  └─ Executes turns in a loop
│
└─ Agent (agent_framework.py)
   ├─ Base class for all agents
   ├─ Tool validation
   ├─ History tracking
   └─ Metrics calculation
```

### File Structure

- **agent_framework.py**: Base classes (Tool, Agent, Turn)
- **gemini_framework.py**: GeminiAgent (Gemini API integration)
- **cli.py**: Command-line interface + example agents
- **requirements.txt**: Python dependencies

---

## 6. Key Concepts Explained

### A. Tool Schema (JSON Schema)

Tells the LLM what parameters a tool accepts.

```python
{
    "type": "object",
    "properties": {
        "account_id": {
            "type": "string",
            "description": "Account ID (e.g., ACC-1001)"
        },
        "amount": {
            "type": "number",
            "description": "Amount in USD"
        }
    },
    "required": ["account_id", "amount"]
}
```

The LLM **cannot call the tool** unless it provides all required fields with correct types.

### B. Turns and History

Each turn is one perceive→reason→act cycle. Save them to:
- **Debug**: See exactly what the agent did
- **Metrics**: Count LM calls, tokens, tool calls
- **Auditing**: Log tools called (important for compliance)

### C. Max Turns

Prevents infinite loops:
```python
agent.run(query, max_turns=5)
```
If agent runs out of turns, it stops (even if not done).

### D. System Prompt

Tells the LLM its role:
```
"You are a logistics agent. Help customers track packages. 
Be friendly and concise."
```

Different agents get different system prompts → different behavior.

---

## 7. Common Patterns

### Pattern 1: Single-Turn Lookup
```python
# User: "What's claim CLM-3321?"
# Agent: Calls get_claim_status(claim_id="CLM-3321") once → Done
```

### Pattern 2: Multi-Turn Workflow
```python
# User: "Transfer $200 and show my new balance"
# Turn 1: Agent calls transfer_funds → Gets transaction ID
# Turn 2: Agent uses result to call get_balance → Done
```

### Pattern 3: Tool Chaining
```python
# User: "Where will my package arrive?"
# Turn 1: Agent calls lookup_shipment → Gets location
# Turn 2: Agent calls estimate_delivery using location → Done
```

---

## 8. Error Handling

### Schema Validation
```python
tool.validate_input({"shipment_id": 123})  # ❌ Wrong type
# Returns: (False, "Parameter 'shipment_id' must be a string")
```

### Tool Execution
```python
status, result = tool.execute(args)
if status == ToolStatus.ERROR:
    print(f"Tool failed: {result['error']}")
```

### LLM Error
```python
try:
    agent.run(user_input)
except ValueError as e:
    print(f"API error: {e}")  # E.g., missing GEMINI_API_KEY
```

---

## 9. Metrics You're Tracking

| Metric | What it means |
|--------|---------------|
| **Turns** | How many perceive→act cycles |
| **LM Calls** | How many times you called Gemini |
| **Tool Calls** | How many functions the agent invoked |
| **Tokens** | Rough cost estimate |
| **Success Rate** | % of turns where tools succeeded |

Use these to:
- Monitor cost (LM calls × cost per call)
- Debug efficiency (too many turns?)
- Track reliability (success rate drops = something broke)

---

## 10. Running the CLI

### List agents
```bash
python cli.py --list-agents
```

### Get agent details
```bash
python cli.py logistics --info
```

### Run with Gemini (requires GEMINI_API_KEY)
```bash
export GEMINI_API_KEY=your_key_here
python cli.py logistics "Where is package SHIP-8842?"
```

### Run simulated (no API key)
```bash
python cli.py banking "What's my balance?" --simulated
```

---

## 11. Extending the System

### Add a New Tool
```python
def new_tool_handler(param1: str) -> dict:
    # Your logic here
    return {"result": "..."}

new_tool = Tool(
    name="my_tool",
    description="What it does",
    input_schema={
        "type": "object",
        "properties": {
            "param1": {"type": "string"}
        },
        "required": ["param1"],
    },
    handler=new_tool_handler,
)
```

### Add a New Agent
```python
AGENTS["my_agent"] = {
    "description": "...",
    "system_prompt": "...",
    "tools": [new_tool, other_tool],
}
```

### Add Error Handling
```python
try:
    result = tool.execute(args)
except TimeoutError:
    print("Tool took too long")
except Exception as e:
    print(f"Unexpected error: {e}")
```

---

## 12. Next Steps

1. **Run the existing agents**: Try each of the 3 agents (logistics, insurance, banking)
2. **Add a tool**: Create a new tool and add it to an agent
3. **Add an agent**: Define a new domain (e.g., "support" agent)
4. **Deploy**: Turn the CLI into a web server or Discord bot
5. **Improve**: Add better error messages, logging, output formatting

---

## Resources

- **Gemini Docs**: https://ai.google.dev/gemini-api
- **JSON Schema**: https://json-schema.org/ (for defining tool inputs)
- **ReAct Paper**: https://arxiv.org/abs/2210.03629 (the agent concept)

Happy building! 🚀
