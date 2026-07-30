# Agent Prototypes Guide

Six runnable Python prototypes demonstrating agent concepts from basic loop tracing to real LLM integration.

## File Structure

```
prototypes/
├── agent_framework.py              Core: Tool, Agent, Turn, SimulatedLLM
├── claude_framework.py             Claude API integration
├── requirements.txt                Dependencies (anthropic)
│
├── HANDS-ON SIMULATED (no API key)
├── h1_logistics.py                 Trace the agent loop
├── h2_insurance.py                 Typed tools with JSON Schema
├── h3_banking.py                   Agent vs pipeline comparison
│
└── CLAUDE VARIANTS (requires ANTHROPIC_API_KEY)
   ├── claude_h1_logistics.py       Real Claude for logistics
   ├── claude_h2_insurance.py       Real Claude for insurance
   └── claude_h3_banking.py         Real Claude for banking
```

## Prerequisites

- Python 3.10+
- **For simulated prototypes**: No external dependencies (stdlib only)
- **For Claude variants**: `pip install -r requirements.txt` + `ANTHROPIC_API_KEY`

## Quick Start

### Simulated (no API key needed)

```bash
# All tools work instantly with keyword-matching LLM
python h1_logistics.py      # Trace agent loop
python h2_insurance.py      # Schema validation
python h3_banking.py        # Agent vs pipeline
```

### Claude (requires API key)

```bash
# Get key from https://console.anthropic.com/keys
export ANTHROPIC_API_KEY=your_key_here

python claude_h1_logistics.py
python claude_h2_insurance.py
python claude_h3_banking.py
```

---

## Prototype Breakdown

### H1 – Logistics: Trace the Agent Loop

**File**: `h1_logistics.py` (Simulated) / `claude_h1_logistics.py` (Claude)

Demonstrates every perceive → reason → act → observe turn on a shipment query.

```
User: "Where is package SHIP-8842? When will it arrive?"
    ↓
Agent thinks: "I should look up the shipment status"
    ↓
Calls: lookup_shipment(shipment_id="SHIP-8842")
    ↓
Observes: {"status": "in_transit", "eta": "2024-08-02", ...}
    ↓
Responds: "Your package is in Chicago, arriving Aug 2"
```

**What it teaches**:
- Complete agent loop (perceive → reason → act → observe)
- Tool discovery & calling
- Turn history & metrics

**Run**:
```bash
python h1_logistics.py          # Instant (no API)
python claude_h1_logistics.py   # Real Claude
```

---

### H2 – Insurance: Typed Tools with JSON Schema

**File**: `h2_insurance.py` (Simulated) / `claude_h2_insurance.py` (Claude)

Defines tools with strict JSON-Schema validation.

```python
Tool(
    name="get_claim_status",
    input_schema={
        "type": "object",
        "properties": {
            "claim_id": {"type": "string"}
        },
        "required": ["claim_id"],
    },
    handler=get_claim_status,
)
```

**What it teaches**:
- JSON Schema validation (prevents invalid tool calls)
- Type safety (string vs number, required fields)
- Tool metadata (description, timeout, cost)

**Scenarios**:
1. Valid claim `CLM-3321` → tool executes
2. Policy lookup → validation succeeds
3. Bad input → validation fails gracefully

**Run**:
```bash
python h2_insurance.py          # See validation in action
python claude_h2_insurance.py   # Real Claude with schema
```

---

### H3 – Banking: Agent vs Pipeline

**File**: `h3_banking.py` (Simulated) / `claude_h3_banking.py` (Claude)

Same task (transfer + check balance) implemented two ways:

1. **ReAct Agent Loop**
   - LLM decides what to do
   - Multi-turn capable
   - Flexible but slower

2. **Hardcoded Pipeline**
   - Explicit if-then-else logic
   - No LLM calls
   - Efficient but rigid

**Comparison**:

| Metric | Agent | Pipeline |
|--------|-------|----------|
| Turns | 1-3 | 1 |
| LM Calls | 1-3 | 0 |
| Tool Calls | 1-2 | 1-2 |
| Cost | Higher | Lower |
| Flexibility | High | Low |
| Reasoning | Yes | No |

**What it teaches**:
- Trade-offs: flexibility vs efficiency
- When to use agents vs pipelines
- Cost considerations

**Run**:
```bash
python h3_banking.py            # See comparison
python claude_h3_banking.py     # Real Claude comparison
```

---

## How to Use MCP Servers

**Current implementation**: Tools are Python functions defined locally.

**To add MCP server support**:

1. **MCP Servers** (external services)
   ```python
   # Example: Database MCP server
   import mcp
   async with mcp.connect("sse", "http://localhost:3000"):
       result = await client.call_tool("query_db", {"sql": "..."})
   ```

2. **Connect to ClaudeAgent**
   ```python
   # Add MCP tools to your agent
   mcp_tools = await discovery.discover_mcp_tools()
   agent_tools = [mcp_tools] + [local_tool1, local_tool2]
   agent = ClaudeAgent(tools=agent_tools)
   ```

3. **Benefits**:
   - Reusable across projects
   - Managed externally
   - No local implementation

**For this project**: We use local Python functions (simpler, no external service needed). To use MCP, wrap them:

```python
# Instead of:
Tool(name="lookup_shipment", handler=lookup_shipment_func)

# Use MCP:
mcp_tool = await client.call_tool("lookup_shipment", {"id": "SHIP-8842"})
```

---

## Architecture Comparison

### Simulated vs Claude

| Aspect | Simulated | Claude |
|--------|-----------|--------|
| LLM | Keyword matching | Real Claude API |
| Speed | Instant | 1-2 seconds |
| Cost | Free | ~$0.001-0.01/call |
| Reproducibility | Always same | Variable |
| Reasoning | None | Real reasoning |
| Use case | Testing/learning | Production |

### Both use same framework

```
agent_framework.py
├── Tool           (function + schema)
├── Agent          (tool manager + history)
├── Turn           (one perceive→act cycle)
└── SimulatedLLM   (keyword matching)

claude_framework.py
├── ClaudeAgent    (extends Agent)
├── Claude API     (real reasoning)
└── Same tools!    (no changes needed)
```

**Key insight**: Same tools work with both simulated and real LLM. Just swap the Agent class.

---

## Key Concepts

### Tool Definition

A tool needs:
- **name**: identifier (e.g., "lookup_shipment")
- **description**: what it does
- **input_schema**: JSON Schema validation
- **handler**: Python function to execute

```python
Tool(
    name="lookup_shipment",
    description="Look up shipment status by ID",
    input_schema={
        "type": "object",
        "properties": {
            "shipment_id": {"type": "string", "description": "Shipment ID"}
        },
        "required": ["shipment_id"],
    },
    handler=lookup_shipment,  # Python function
)
```

### The ReAct Loop

```
1. PERCEIVE: User asks something
2. REASON:   LLM decides which tool(s) to call
3. ACT:      You execute those tools
4. OBSERVE:  Get results back
5. RESPOND:  LLM generates response

→ Repeat until done
```

### Validation

Schema prevents invalid tool calls:

```python
# Schema says: "shipment_id must be a string"
agent.tools["lookup_shipment"].validate_input({"shipment_id": 123})
# Returns: (False, "Parameter 'shipment_id' must be a string")
```

---

## RUN THE PROTOTYPES

### Option 1: Explore (No API Key)

```bash
cd /home/labuser/Desktop/AI\ agent

# See agent loop in action
python h1_logistics.py

# See validation
python h2_insurance.py

# Compare approaches
python h3_banking.py
```

### Option 2: Learn (With API Key)

```bash
# Install dependencies
pip install -r requirements.txt

# Set API key
export ANTHROPIC_API_KEY=your_key_here

# Run with real Claude
python claude_h1_logistics.py
python claude_h2_insurance.py
python claude_h3_banking.py
```

### Option 3: Understand

1. Read LEARNING.md (concepts)
2. Read DEVELOPER_GUIDE.md (details)
3. Explore agent_framework.py (code)
4. Run prototypes (see it work)

---

## Next Steps

1. **Run all 6 prototypes** (simulated first, then Claude)
2. **Modify a prototype**: Change system prompt or add tool
3. **Create your own**: Copy h1_logistics.py, customize
4. **Add MCP support**: Integrate MCP servers
5. **Deploy**: Turn into web API or bot

---

## API Costs (Rough)

Using Claude Opus:

```
h1_logistics.py  → ~1 call × 0.001 = $0.001
h2_insurance.py  → ~2 calls × 0.001 = $0.002
h3_banking.py    → ~3 calls × 0.001 = $0.003
─────────────────────────────
Total: ~$0.006 to run all 3
```

(Prices vary; see https://www.anthropic.com/pricing for current rates)

Using Haiku (cheaper):
```
Same queries → ~10x cheaper
```

---

## Questions?

- **How does it work?** → Read LEARNING.md
- **Show me the code** → Read agent_framework.py
- **How do I extend?** → Copy a prototype and modify
- **MCP setup?** → See "How to Use MCP Servers" above

---

**Ready?** Start with `python h1_logistics.py` 🚀
