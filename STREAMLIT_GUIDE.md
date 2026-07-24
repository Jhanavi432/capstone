# Streamlit UI Guide

Interactive web interface for running agents and visualizing their reasoning process.

## Quick Start

### Installation

```bash
pip install streamlit
```

### Run

```bash
cd "/home/labuser/Desktop/AI agent"
streamlit run streamlit_ui.py
```

Browser opens automatically at `http://localhost:8501`

---

## Features

### 1. Agent Selection
- Dropdown to switch between **Logistics**, **Insurance**, **Banking** agents
- Each agent has different tools
- Shows agent description and available tools

### 2. Agent Query Input
- Text box to enter your query
- Examples provided as placeholder
- "Run Agent" button to execute

### 3. Performance Metrics (Tab 1)
Shows 4 key metrics:
- **Turns**: How many perceive→act cycles?
- **LM Calls**: How many times called LLM?
- **Tool Calls**: How many tools executed?
- **Success Rate**: Percentage of successful turns

### 4. Agent Trace (Tab 2)
Detailed step-by-step breakdown:
- **Agent Thought**: What the agent is thinking
- **Tool Calls**: Which tools called with what arguments
- **Results**: Tool execution results (success/error)
- **Response**: Agent's final response

---

## User Workflows

### Workflow 1: Quick Test

1. Select **Logistics** agent
2. Enter: `"Where is SHIP-8842?"`
3. Click "Run Agent"
4. See results in tabs:
   - **Metrics tab**: Turn count, success rate
   - **Trace tab**: Detailed reasoning

### Workflow 2: Understand Agent Reasoning

1. Select any agent
2. Ask a question
3. Click "Trace" tab
4. Expand each turn
5. See:
   - What agent thought
   - What tools it called
   - What results came back
   - How it responded

### Workflow 3: Compare Agents

1. Run query on **Logistics** agent → See trace
2. Switch to **Insurance** agent
3. Enter similar query
4. Compare metrics and reasoning

---

## Interface Components

### Sidebar (Left)
- **Agent selector**: Choose which agent to use
- **Agent description**: What this agent does
- **Tool list**: Available tools for this agent

### Main Area
- **Query input**: Type your question
- **Run button**: Execute the query
- **Results tabs**: Metrics and Trace views

### Metrics Tab
Clean card layout showing:
```
┌─────┐  ┌────┐  ┌──────┐  ┌────────┐
│ 1   │  │ 1  │  │ 1    │  │ 100%   │
│ Turn│  │ LM │  │ Tool │  │Success │
└─────┘  └────┘  └──────┘  └────────┘
```

### Trace Tab
Collapsible turns showing:
```
▼ Turn 1: "Where is my package?"
  🧠 Agent Thought: "I should look up shipment..."
  🔧 Tool Calls:
     lookup_shipment({"shipment_id": "SHIP-8842"})
  📊 Results:
     ✅ lookup_shipment: success
        {"status": "in_transit", ...}
  💬 Response: "Your package is in Chicago..."
```

---

## Example Queries

### Logistics Agent
```
"Where is SHIP-8842?"
"When will my package arrive?"
"Track shipment SHIP-9901"
```

### Insurance Agent
```
"Check claim CLM-3321"
"What's my policy coverage?"
"Status of claim CLM-1107"
```

### Banking Agent
```
"What's my balance?"
"Transfer $200 from checking to savings"
"Show my account balance"
```

---

## How It Works

1. **User enters query** in text box
2. **Selects agent** from sidebar
3. **Clicks "Run Agent"**
4. Backend:
   - Creates Agent with tools
   - Runs simulated LLM
   - LLM evaluates query
   - Tools are called
   - Results captured
5. **Results displayed**:
   - Metrics tab: Summary stats
   - Trace tab: Detailed steps

---

## Agent Flow Visualization

```
User Query
    ↓
[Agent Selected] ---→ Load Tools
    ↓
[Run Agent] ----→ Create Agent instance
    ↓
[Simulated LLM] ----→ Evaluate query
    ↓
[Parse Result] ----→ Extract tool calls
    ↓
[Execute Tools] ----→ Call functions
    ↓
[Log Turn] ----→ Save to history
    ↓
[Display Result] ----→ Render in UI
    ├─ Metrics Tab: Show stats
    └─ Trace Tab: Show details
```

---

## Extending the UI

### Add New Agent

1. Define tools (handlers + schema)
2. Add to `AGENTS` dict:

```python
AGENTS["MyAgent"] = {
    "description": "What it does",
    "tools": [tool1, tool2, ...],
}
```

3. Restart Streamlit: `streamlit run streamlit_ui.py`

### Add New Metric

Update `render_metrics()`:

```python
def render_metrics(agent: Agent) -> None:
    metrics = agent.get_metrics()
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("My Metric", metrics["value"])
```

### Customize Colors

Streamlit uses `.streamlit/config.toml`:

```toml
[theme]
primaryColor = "#FF6B6B"
backgroundColor = "#F0F0F0"
secondaryBackgroundColor = "#E8E8E8"
textColor = "#262730"
```

---

## Troubleshooting

### "No runs yet" message
→ Enter a query and click "Run Agent"

### Agent not responding
→ Check tool definitions match agent config
→ Verify JSON schema is valid

### Query not matching tools
→ Use exact IDs (SHIP-8842, CLM-3321, ACC-1001)
→ Check sidebar for available tools

### Streamlit not starting
→ Install: `pip install streamlit`
→ Run: `streamlit run streamlit_ui.py`

---

## Next Steps

### Enhance the UI
- [ ] Add Claude API support (real LLM)
- [ ] Store query history
- [ ] Export traces as JSON
- [ ] Real-time streaming responses
- [ ] Dark mode toggle

### Add Features
- [ ] Tool parameter form builder
- [ ] Cost calculator
- [ ] Query templates
- [ ] Conversation history
- [ ] Export metrics reports

### Deploy
- [ ] Streamlit Cloud (free)
- [ ] Docker container
- [ ] AWS/GCP/Azure

---

## Command Reference

```bash
# Run UI
streamlit run streamlit_ui.py

# Run with custom port
streamlit run streamlit_ui.py --server.port 8001

# Run in headless mode
streamlit run streamlit_ui.py --logger.level=debug

# Reset cache
streamlit cache clear
```

---

## File Structure

```
streamlit_ui.py
├── Agent definitions (Logistics, Insurance, Banking)
├── Tool handlers (lookup_shipment, get_claim_status, etc.)
├── main() function
│   ├── Sidebar (agent selection)
│   ├── Main area (query input)
│   └── Tabs (metrics + trace)
└── Helper functions
    ├── render_trace_viewer()
    └── render_metrics()
```

---

## API: How to Use Programmatically

Instead of Streamlit, use CLI:

```python
from agent_framework import Agent, Tool

agent = Agent("Logistics", tools=[...])
result = agent.run("Where is SHIP-8842?")
print(agent.get_metrics())
```

See `h1_logistics.py` for examples.

---

## Performance Notes

- **Simulated LLM**: Instant (< 1ms)
- **Claude API**: ~1-2 seconds per query
- **UI rendering**: Streamlit optimizes automatically

For real LLM:
```python
from claude_framework import ClaudeAgent

agent = ClaudeAgent("Logistics", tools=[...])
```

---

**Ready?** Run `streamlit run streamlit_ui.py` and start exploring agents! 🚀
