# AI Agent CLI – Complete Index

Welcome! This is your guide to all the files and how to use them.

---

## 📖 Start Here (Pick Your Path)

### 🚀 **Quick Start** (5 minutes)
1. Read: [README.md](README.md) – Get running in minutes
2. Run:  `python cli.py --list-agents`
3. Try:  `python cli.py logistics "Where is SHIP-8842?" --simulated`

### 📚 **Learning** (1-2 hours)
1. Read: [QUICK_REFERENCE.md](QUICK_REFERENCE.md) – CLI cheat sheet
2. Read: [LEARNING.md](LEARNING.md) – Deep dive on agent concepts
3. Read: [DEVELOPER_GUIDE.md](DEVELOPER_GUIDE.md) – Line-by-line loop walkthrough
4. Explore: Look at [agent_framework.py](agent_framework.py) and [cli.py](cli.py)

### 💻 **Building** (Next few days)
1. Understand: [agent_framework.py](agent_framework.py) – Core classes
2. Understand: [gemini_framework.py](gemini_framework.py) – LLM integration
3. Modify: [cli.py](cli.py) – Add new tools/agents
4. Deploy: See "Deployment" section below

### 🏢 **Production** (This week)
1. Read: [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md) – Overview + next steps
2. Set up: Get [Gemini API key](https://aistudio.google.com/app/apikeys)
3. Test: Run agents with real LLM (not simulated)
4. Deploy: Choose a deployment method (web, bot, serverless)

---

## 📁 File Directory

### Guides & Documentation

| File | Length | Purpose | Audience |
|------|--------|---------|----------|
| **[README.md](README.md)** | 450 lines | Getting started, CLI commands, examples | Everyone |
| **[QUICK_REFERENCE.md](QUICK_REFERENCE.md)** | 150 lines | CLI cheat sheet, quick lookup | Users |
| **[LEARNING.md](LEARNING.md)** | 400 lines | Deep dive on agent concepts, patterns | Developers |
| **[DEVELOPER_GUIDE.md](DEVELOPER_GUIDE.md)** | 300 lines | Line-by-line loop walkthrough | Developers |
| **[PROJECT_SUMMARY.md](PROJECT_SUMMARY.md)** | 200 lines | Overview, design decisions, next steps | Tech leads |
| **[INDEX.md](INDEX.md)** | This file | Navigation guide | Everyone |

### Code Files

| File | Lines | Purpose |
|------|-------|---------|
| **[agent_framework.py](agent_framework.py)** | 200 | Core classes: Tool, Agent, Turn, SimulatedLLM |
| **[gemini_framework.py](gemini_framework.py)** | 150 | GeminiAgent + ReAct loop implementation |
| **[cli.py](cli.py)** | 300 | CLI + 3 agents (logistics, insurance, banking) |
| **[requirements.txt](requirements.txt)** | 1 | Python dependencies |

---

## 🎓 Learning Paths

### Path 1: **I Want to Run an Agent** ⏱️ 5 minutes

```
README.md (section: Quick Start)
    ↓
Run: python cli.py logistics "Where is SHIP-8842?" --simulated
    ↓
Done!
```

### Path 2: **I Want to Understand How It Works** ⏱️ 1-2 hours

```
README.md (full)
    ↓
QUICK_REFERENCE.md
    ↓
LEARNING.md → Read sections 1-6
    ↓
DEVELOPER_GUIDE.md → Walk through the loop
    ↓
agent_framework.py → See the code
```

### Path 3: **I Want to Build My Own Agent** ⏱️ 3-5 hours

```
Paths 1 + 2 (above)
    ↓
DEVELOPER_GUIDE.md (full)
    ↓
agent_framework.py (read & annotate)
    ↓
gemini_framework.py (understand GeminiAgent)
    ↓
cli.py (understand how agents are wired)
    ↓
Add a new tool to existing agent
    ↓
Add a new agent
    ↓
Test with --simulated and with Gemini
```

### Path 4: **I Want to Deploy to Production** ⏱️ 1 day

```
Paths 1 + 2 + 3 (above)
    ↓
PROJECT_SUMMARY.md (section: Deployment Options)
    ↓
Choose your platform:
   • Web API (Flask/FastAPI)
   • Discord bot
   • Slack bot
   • AWS Lambda
    ↓
Implement & test
    ↓
Deploy!
```

---

## 🚀 Common Tasks

### Run an Agent
```bash
python cli.py logistics "Where is SHIP-8842?" --simulated
```
See [QUICK_REFERENCE.md](QUICK_REFERENCE.md#cli-commands-cheat-sheet)

### List All Agents
```bash
python cli.py --list-agents
```
See [README.md](README.md#list-agents)

### Show Agent Details
```bash
python cli.py logistics --info
```
See [README.md](README.md#show-agent-details)

### Add a New Tool
See [README.md](README.md#adding-new-agents) → 3 steps

### Add a New Agent
See [README.md](README.md#adding-new-agents) → 1 step

### Install Gemini
```bash
python cli.py --install-gemini
```
Or manually: `pip install google-generativeai`

### Run with Real LLM
```bash
export GEMINI_API_KEY=your_key
python cli.py logistics "Where is SHIP-8842?"  # No --simulated
```

---

## 💡 Key Concepts (30-Second Summary)

| Concept | What it is | Learn more |
|---------|-----------|-----------|
| **Tool** | Function agent can call | [LEARNING.md#a-tools](LEARNING.md) |
| **Schema** | Rules for tool inputs | [LEARNING.md#a-tool-schema](LEARNING.md) |
| **Agent** | Autonomous program | [LEARNING.md#what-is-an-agent](LEARNING.md) |
| **Turn** | One perceive→act cycle | [LEARNING.md#c-turns](LEARNING.md) |
| **ReAct** | Reason + Act loop | [LEARNING.md#how-the-llm-works](LEARNING.md) |
| **Function Calling** | LLM asks → you execute | [DEVELOPER_GUIDE.md](DEVELOPER_GUIDE.md) |

---

## 🎯 3 Working Agents

### 1. Logistics 📦
- **Query**: Track shipments
- **Tools**: `lookup_shipment`, `get_estimated_delivery`
- **Example**: `python cli.py logistics "Where is SHIP-8842?" --simulated`
- **Docs**: [README.md#1-logistics](README.md)

### 2. Insurance 📋
- **Query**: Check claims & coverage
- **Tools**: `get_claim_status`, `check_policy_coverage`
- **Example**: `python cli.py insurance "Check CLM-3321" --simulated`
- **Docs**: [README.md#2-insurance](README.md)

### 3. Banking 💳
- **Query**: Manage accounts
- **Tools**: `get_account_balance`, `transfer_funds`
- **Example**: `python cli.py banking "Transfer $200" --simulated`
- **Docs**: [README.md#3-banking](README.md)

---

## 🔧 Architecture Overview

```
agent_framework.py
├── Tool              (function + schema validation)
├── Agent             (tool manager + history + metrics)
├── Turn              (one perceive→act cycle)
└── SimulatedLLM      (keyword-matching for testing)

gemini_framework.py
├── GeminiAgent       (extends Agent)
├── LLM integration   (calls Gemini API)
├── Message building  (formats requests)
└── Response parsing  (extracts tool calls)

cli.py
├── Agent definitions (logistics, insurance, banking)
├── Tool definitions  (6 tools total)
├── CLI commands      (run, list, info)
└── Argument parsing  (argparse)
```

See [DEVELOPER_GUIDE.md](DEVELOPER_GUIDE.md) for detailed walkthrough.

---

## 📊 Metrics You Get

After each agent run:
```
Turns: 1             How many loops did it take?
LM Calls: 1          How many Gemini API calls?
Tool Calls: 1        How many functions executed?
Success Rate: 100%   % of turns without errors
```

Use for: cost monitoring, efficiency, reliability. See [QUICK_REFERENCE.md#understanding-metrics](QUICK_REFERENCE.md).

---

## ❓ Troubleshooting

**"ModuleNotFoundError: No module named 'google.generativeai'"**
→ `pip install google-generativeai`

**"GEMINI_API_KEY not set"**
→ `export GEMINI_API_KEY=your_key`

**"Agent didn't find the tool"**
→ `python cli.py <agent> --info` (show available tools)

**"Agent keeps returning same response"**
→ You're using `--simulated`. For real responses: remove the flag and set `GEMINI_API_KEY`

See [README.md#troubleshooting](README.md) for more.

---

## 🚢 Deployment Options

Choose one:

| Platform | Effort | Cost | Use case |
|----------|--------|------|----------|
| **Web API** (Flask) | 2 hours | ~$0/month | Internal tool |
| **Discord Bot** | 1 hour | Free | Team chat |
| **Slack Bot** | 1 hour | Free | Team chat |
| **AWS Lambda** | 3 hours | ~$1-10/month | Serverless |

See [PROJECT_SUMMARY.md#deployment-options](PROJECT_SUMMARY.md).

---

## 📈 Next Steps

**This week:**
- [ ] Run all 3 agents
- [ ] Get Gemini API key
- [ ] Read LEARNING.md
- [ ] Add 1 new tool

**Next week:**
- [ ] Create new agent
- [ ] Test end-to-end with Gemini
- [ ] Choose deployment method
- [ ] Provision infrastructure

**This month:**
- [ ] Deploy to production
- [ ] Monitor performance
- [ ] Add monitoring/logging
- [ ] Build monitoring dashboard

See [PROJECT_SUMMARY.md#whats-next](PROJECT_SUMMARY.md) for details.

---

## 🎓 Resources

- **[Gemini API Docs](https://ai.google.dev/)** – Official docs
- **[JSON Schema](https://json-schema.org/)** – Learn schema validation
- **[ReAct Paper](https://arxiv.org/abs/2210.03629)** – Agent concept
- **[Function Calling](https://ai.google.dev/docs/function_calling)** – How it works

---

## 📞 Questions?

**How do I...**

| Question | Answer |
|----------|--------|
| Run an agent? | [QUICK_REFERENCE.md](QUICK_REFERENCE.md) |
| Learn concepts? | [LEARNING.md](LEARNING.md) |
| Add a tool? | [README.md#adding-new-agents](README.md) |
| Deploy? | [PROJECT_SUMMARY.md#deployment-options](PROJECT_SUMMARY.md) |
| Understand the code? | [DEVELOPER_GUIDE.md](DEVELOPER_GUIDE.md) |

Or search the docs for your question!

---

## 📋 Quick Checklist

- ✅ Cloned repository
- [ ] Ran `python cli.py --list-agents`
- [ ] Ran `python cli.py logistics "..." --simulated`
- [ ] Read README.md
- [ ] Read QUICK_REFERENCE.md
- [ ] Got Gemini API key
- [ ] Ran agent with real LLM
- [ ] Read LEARNING.md
- [ ] Read DEVELOPER_GUIDE.md
- [ ] Added new tool
- [ ] Created new agent
- [ ] Deployed to production

---

**Ready?** Start with [README.md](README.md) → 5 minute setup! 🚀
