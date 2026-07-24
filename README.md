# End-to-End AI Agent CLI

A production-ready CLI tool for building and running AI agents with Google Gemini. Includes 3 runnable agents (logistics, insurance, banking) and comprehensive learning materials.

```
📦 Package Tracking        📋 Insurance Claims       💳 Banking & Transfers
🤖 Agent Loop: 40+ lines   ✅ Schema Validation      📊 Multi-turn Sessions
💡 Tutorial Included       🔧 Easy Extension        🛡️ Safe & Typed
```

---

## Quick Start (60 seconds)

### 1. Clone & Install

```bash
cd /home/labuser/Desktop/AI\ agent

# Option A: No API key needed (simulated mode)
python cli.py --list-agents

# Option B: With Gemini API (real LLM)
pip install -r requirements.txt
export GEMINI_API_KEY=your_api_key
python cli.py logistics "Where is SHIP-8842?"
```

### 2. Run Examples

```bash
# Simulated (no API, instant)
python cli.py logistics "Where is my package SHIP-8842?" --simulated
python cli.py insurance "Check claim CLM-3321" --simulated
python cli.py banking "Transfer $200 from checking to savings" --simulated

# Gemini (requires API key)
python cli.py logistics "Where is my package?"  # Uses real Gemini
python cli.py --list-agents  # Show all agents
python cli.py logistics --info  # Show tools for logistics agent
```

### 3. Get Your API Key

1. Go to https://aistudio.google.com/app/apikeys
2. Click "Create API Key"
3. Copy and paste into your terminal:
   ```bash
   export GEMINI_API_KEY=xyz...abc
   ```

---

## How It Works

### The Agent Loop (5 Steps)

Every agent runs this cycle:

```
User Input
    ↓
[LLM Thinks] "I should call lookup_shipment"
    ↓
[Execute Tool] lookup_shipment(shipment_id="SHIP-8842")
    ↓
[Observe Result] {"status": "in_transit", "eta": "Aug 2"}
    ↓
[Generate Response] "Your package is in Chicago, arriving Aug 2"
```

This is called **ReAct** (Reason + Act).

### Files & Architecture

```
cli.py                    ← Main CLI entry point
├─ Agent definitions      ← Tour agents (logistics, insurance, banking)
└─ CMD functions          ← run_agent(), list_agents(), etc.

agent_framework.py        ← Core classes (Tool, Agent, Turn, SimulatedLLM)
gemini_framework.py       ← GeminiAgent (Gemini API integration)
requirements.txt          ← Python dependencies
LEARNING.md              ← Deep dive on agent concepts (READ THIS!)
```

---

## Understanding the Code

### Tool Definition

Tools are functions the agent can call. Define with schema:

```python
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
    handler=lookup_shipment,  # Python function
)
```

**Key idea**: Schema tells the LLM what parameters are needed + types.

### Agent Loop (Simplified)

From `gemini_framework.py`:

```python
def run(user_input, max_turns=5):
    for turn in range(max_turns):
        # 1. Send to Gemini with tools
        response = gemini.generate_content(
            messages=history,
            tools=[tool definitions]
        )

        # 2. Parse thought + tool calls
        thought = response.text
        tool_calls = response.tool_calls

        # 3. Execute each tool
        for call in tool_calls:
            result = call.handler(**call.args)

        # 4. Add results to history
        history.append(("assistant", response))
        history.append(("user", f"Results: {result}"))

        # 5. Stop if no more tools or max turns
        if not tool_calls or turn >= max_turns:
            return response
```

### Simulated vs Gemini

| Mode | How it works | When to use |
|------|-------------|-----------|
| **Simulated** | Keyword matching (no API) | Testing, learning, no API key |
| **Gemini** | Real LLM with function calling | Production, complex queries |

Use `--simulated` flag to run without API key.

---

## CLI Commands

### Run an Agent

```bash
python cli.py <agent> "<query>" [--simulated] [--info]
```

**Examples:**
```bash
# Logistics
python cli.py logistics "Where is SHIP-8842?" --simulated

# Insurance
python cli.py insurance "Check claim CLM-3321" --simulated

# Banking
python cli.py banking "What's my balance?" --simulated
```

### List Agents

```bash
python cli.py --list-agents
```

Output:
```
🤖 Available Agents:

  LOGISTICS
    Track shipments and view delivery estimates
    Tools: lookup_shipment, get_estimated_delivery

  INSURANCE
    Check insurance claims and policy coverage
    Tools: get_claim_status, check_policy_coverage

  BANKING
    Check account balance and transfer funds
    Tools: get_account_balance, transfer_funds
```

### Show Agent Details

```bash
python cli.py logistics --info
```

Shows full tool schemas and capabilities.

### Install Gemini

```bash
python cli.py --install-gemini
```

Shows step-by-step setup instructions.

---

## Examples

### 1️⃣ Logistics Agent

```bash
$ python cli.py logistics "Where is my package SHIP-8842?" --simulated

🤖 Running logistics agent...

Turn 1: Where is my package SHIP-8842?
  Thought: I should look up the shipment status for SHIP-8842.
  Tool Call: lookup_shipment({"shipment_id": "SHIP-8842"})
    → lookup_shipment: success
       Result: {
        "status": "in_transit",
        "current_location": "Chicago, IL",
        "eta": "2024-08-02"
       }

✅ Response: Based on the results: [...]
📊 Metrics: Turns: 1, LM Calls: 1, Tool Calls: 1, Success Rate: 100%
```

### 2️⃣ Insurance Agent

```bash
$ python cli.py insurance "Check claim CLM-3321" --simulated

Turn 1: What is the status of claim CLM-3321?
  Thought: I should check the status of claim CLM-3321.
  Tool Call: get_claim_status({"claim_id": "CLM-3321"})
    → get_claim_status: success
       Result: {
        "status": "under_review",
        "amount": 5000,
        "submitted_date": "2024-07-15"
       }

✅ Response: Based on the results: [...]
📊 Success Rate: 100%
```

### 3️⃣ Banking Agent

```bash
$ python cli.py banking "Transfer \$200" --simulated

Turn 1: Transfer $200 from checking to savings
  Thought: I should transfer $200.0 between accounts.
  Tool Call: transfer_funds({...})
    → transfer_funds: success
       Result: {
        "transaction_id": "TXN-12345",
        "amount": 200.0,
        "status": "success"
       }

✅ Response: Based on the results: [...]
📊 Success Rate: 100%
```

---

## Adding New Agents

### Step 1: Write Tool Handlers

```python
def my_tool_handler(param1: str) -> dict:
    """Do something with param1."""
    return {"result": "..."}
```

### Step 2: Define Tool

```python
my_tool = Tool(
    name="my_tool",
    description="What it does",
    input_schema={
        "type": "object",
        "properties": {
            "param1": {"type": "string"}
        },
        "required": ["param1"],
    },
    handler=my_tool_handler,
)
```

### Step 3: Add to AGENTS Dict

```python
AGENTS["my_agent"] = {
    "description": "What this agent does",
    "system_prompt": "You are a helpful agent for X",
    "tools": [my_tool, other_tool],
}
```

### Step 4: Test

```bash
python cli.py my_agent "Your query" --simulated
```

---

## Architecture Deep Dive

### File Breakdown

**cli.py**
- Main entry point
- Defines agents & tools
- CLI argument parsing
- Command handlers

**agent_framework.py**
- `Tool`: Schema validation, execution
- `Agent`: Base class, history tracking, metrics
- `Turn`: Records each perceive→act cycle
- `SimulatedLLM`: Keyword-matching LLM for testing

**gemini_framework.py**
- `GeminiAgent`: Extends Agent with Gemini API
- Manages conversation history
- Parses tool calls from Gemini response
- Runs multi-turn loops

### Class Hierarchy

```
Agent (base)
├── Properties
│   ├── name: str
│   ├── tools: dict[str, Tool]
│   ├── history: list[Turn]
│   └── system_prompt: str
├── Methods
│   ├── run(input) → str
│   ├── log_turn(turn)
│   ├── get_metrics() → dict
│   └── print_trace()
│
└── GeminiAgent (extends Agent)
    ├── Additional Methods
    │   ├── setup_gemini()
    │   ├── _build_tool_definitions()
    │   ├── _extract_text(response)
    │   ├── _extract_tool_calls(response)
    │   └── _estimate_tokens(messages, response)
```

---

## Metrics Explained

After each agent run, you see:

```
📊 Metrics:
   Turns: 1                    ← Number of perceive→act cycles
   LM Calls: 1                 ← How many times you called Gemini
   Tool Calls: 1               ← How many tools the agent invoked
   Success Rate: 100%          ← % of turns where tools succeeded
```

Use these to:
- **Monitor cost**: LM Calls × (cost per call)
- **Debug efficiency**: Too many turns = agent looping
- **Track reliability**: Success rate drops = something broke

---

## Troubleshooting

### "ModuleNotFoundError: No module named 'google.generativeai'"

Install Gemini:
```bash
pip install -r requirements.txt
# or
pip install google-generativeai
```

### "GEMINI_API_KEY not set"

Get an API key and set it:
```bash
export GEMINI_API_KEY=your_key_here
# On Windows:
set GEMINI_API_KEY=your_key_here
```

### "Tool 'xyz' not found"

Check available tools:
```bash
python cli.py <agent> --info
```

### Agent Always Returns Same Response

You're using `--simulated`. In simulated mode, the agent uses keyword matching (not a real LLM). This is intentional. For real responses:
```bash
# Remove --simulated flag
python cli.py logistics "Where is SHIP-8842?"  # Uses Gemini
```

### "Tool call validation failed"

The agent is calling a tool with wrong argument types. Check the schema:
```bash
python cli.py <agent> --info
```

---

## Learning Path

1. **Run the 3 example agents** (5 min)
   ```bash
   python cli.py logistics "Where is SHIP-8842?" --simulated
   python cli.py insurance "Check CLM-3321" --simulated
   python cli.py banking "Transfer $200" --simulated
   ```

2. **Read LEARNING.md** (30 min)
   - Agent concept
   - Tool definitions
   - LLM loop
   - Metrics

3. **Explore the code** (30 min)
   - Read `agent_framework.py` → understand Tool & Agent
   - Read `gemini_framework.py` → understand LLM loop
   - Read `cli.py` → understand how to add agents

4. **Add a new tool** (15 min)
   - Write a handler function
   - Define the Tool with schema
   - Add to an existing agent
   - Test with `--simulated`

5. **Add a new agent** (15 min)
   - Create handler functions
   - Define tools
   - Add to AGENTS dict
   - Test with `--simulated`

6. **Deploy** (1 hour)
   - Option A: Web server (Flask/FastAPI)
   - Option B: Discord bot
   - Option C: Slack bot
   - Option D: Cloud function

---

## Next Steps

- [ ] Run all 3 agents with `--simulated`
- [ ] Get a Gemini API key and test with real LLM
- [ ] Read LEARNING.md for deep dive
- [ ] Add a new tool to an existing agent
- [ ] Create a new agent for your domain
- [ ] Deploy as a web service or bot

---

## Resources

- **Google Gemini Docs**: https://ai.google.dev/gemini-api
- **JSON Schema Guide**: https://json-schema.org/
- **ReAct Paper**: https://arxiv.org/abs/2210.03629 (the agent concept)
- **Function Calling**: https://ai.google.dev/docs/function_calling

---

## License

MIT. Build on it! 🚀
