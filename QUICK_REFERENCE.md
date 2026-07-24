# Quick Reference

## One-Minute Setup

```bash
# No API key needed
python cli.py --list-agents
python cli.py logistics "Where is SHIP-8842?" --simulated

# With Gemini (requires API key from https://aistudio.google.com/app/apikeys)
pip install -r requirements.txt
export GEMINI_API_KEY=your_key
python cli.py logistics "Where is SHIP-8842?"
```

---

## CLI Commands Cheat Sheet

```bash
# List agents
python cli.py --list-agents

# Run agent (with simulated LLM)
python cli.py <agent> "<query>" --simulated

# Run agent (with Gemini)
python cli.py <agent> "<query>"

# Show agent details
python cli.py <agent> --info

# Setup help
python cli.py --install-gemini

# Help
python cli.py --help
```

---

## Available Agents

### Logistics
```bash
python cli.py logistics "Where is SHIP-8842?" --simulated
python cli.py logistics "When will my package arrive?" --simulated
```

Tools: `lookup_shipment`, `get_estimated_delivery`

### Insurance
```bash
python cli.py insurance "Check claim CLM-3321" --simulated
python cli.py insurance "What's my policy coverage?" --simulated
```

Tools: `get_claim_status`, `check_policy_coverage`

### Banking
```bash
python cli.py banking "What's my balance?" --simulated
python cli.py banking "Transfer $200 from checking to savings" --simulated
```

Tools: `get_account_balance`, `transfer_funds`

---

## Key Concepts (30-second version)

| Concept | What it is |
|---------|-----------|
| **Tool** | A function the agent can call (e.g., `lookup_shipment`) |
| **Schema** | Rules for tool inputs (types, required fields) |
| **Turn** | One perceive→reason→act→observe cycle |
| **ReAct** | The agent loop: Reason about what to do, then Act |
| **LLM** | Large Language Model (Gemini, Claude, etc) |
| **Function Calling** | LLM asks to call a tool → you execute it → return results |

---

## Code Structure

```
agent_framework.py      Tool, Agent, SimulatedLLM classes
gemini_framework.py     GeminiAgent (Gemini API integration)
cli.py                  Main CLI + agent definitions
README.md              Getting started guide
LEARNING.md            Deep dive on concepts
```

---

## Add a New Tool (3 steps)

### 1. Write the handler
```python
def my_tool(param: str) -> dict:
    return {"result": "..."}
```

### 2. Define the Tool
```python
Tool(
    name="my_tool",
    description="Does something",
    input_schema={
        "type": "object",
        "properties": {"param": {"type": "string"}},
        "required": ["param"],
    },
    handler=my_tool,
)
```

### 3. Add to agent
```python
AGENTS["my_agent"]["tools"].append(tool)
```

---

## Add a New Agent (1 step)

```python
AGENTS["my_agent"] = {
    "description": "What it does",
    "system_prompt": "You are a helpful agent",
    "tools": [tool1, tool2, ...],
}
```

---

## Understanding Metrics

```
📊 Metrics:
   Turns: 2              ← 2 reason→act cycles
   LM Calls: 2           ← Called Gemini twice
   Tool Calls: 2         ← Executed 2 functions
   Success Rate: 100%    ← All tools worked
```

**Turns** = How many loops did the agent need?
**LM Calls** = How much does this cost?
**Tool Calls** = How many functions did it execute?
**Success Rate** = Did everything work?

---

## Simulated vs Gemini

| | Simulated | Gemini |
|---|-----------|--------|
| API key? | No | Yes |
| Speed | Instant | ~1-2s |
| Accuracy | Keyword matching | Real NLP |
| Cost | Free | ~$0.001/query |
| Use case | Testing, learning | Production |

Use `--simulated` for instant testing. Remove flag for real responses.

---

## Troubleshooting Checklist

- [ ] Is Gemini installed? `pip install google-generativeai`
- [ ] Is API key set? `export GEMINI_API_KEY=...`
- [ ] Are you using `--simulated` for testing? (Removes need for API key)
- [ ] Is the query format correct? "Where is SHIP-8842?" (quotes required in CLI)
- [ ] Did you check agent details? `python cli.py <agent> --info`

---

## Architecture in 30 seconds

```
User Query
    ↓
Agent.run()
├─ GeminiAgent.run() or SimulatedLLM
│  ├─ Format tools + history for LLM
│  ├─ Get response (thought + tool calls)
│  ├─ Parse tool calls
│  ├─ Execute each tool (with validation)
│  ├─ Add results to history
│  └─ Repeat until done or max turns
├─ Log Turn (thought, calls, results)
└─ Return response

print(agent.get_metrics())
```

---

## One More Thing

Read **LEARNING.md** for the full story. It has:
- Deep dive on agent concepts
- How function calling works
- Multi-turn examples
- Error handling patterns
- Design patterns (tool chaining, multi-step workflows)

Then explore the code:
- `agent_framework.py` → Core classes
- `gemini_framework.py` → LLM integration
- `cli.py` → How to tie it together

---

**Happy building! 🚀**
