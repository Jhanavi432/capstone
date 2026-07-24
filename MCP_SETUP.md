# MCP Server Setup Guide

How to use your agents as MCP servers in Claude Desktop.

## What is MCP?

**Model Context Protocol** – Allows Claude to discover and use your tools/agents.

Instead of:
```
You → Claude → Manual integration
```

With MCP:
```
You ← Claude ← Auto-discover tools
```

Claude can see all your agent tools and call them directly.

---

## Files Created

| File | Purpose |
|------|---------|
| `claude_desktop_config.json` | Configuration for Claude Desktop |
| `mcp_server_agents.py` | MCP server exposing agents as tools |
| `MCP_SETUP.md` | This guide |

---

## Setup (Claude Desktop)

### Mac Setup

1. **Find Claude Desktop config location**
   ```bash
   # Usually here:
   ~/Library/Application\ Support/Claude/claude_desktop_config.json
   ```

2. **Copy our config**
   ```bash
   cp /home/labuser/Desktop/AI\ agent/claude_desktop_config.json \
      ~/Library/Application\ Support/Claude/claude_desktop_config.json
   ```

3. **Or merge manually** (if you have existing config)
   ```json
   {
     "mcpServers": {
       "custom-agents": {
         "command": "python",
         "args": [
           "/home/labuser/Desktop/AI agent/mcp_server_agents.py"
         ]
       }
     }
   }
   ```

4. **Restart Claude Desktop** (⌘Q then reopen)

### Windows Setup

1. **Find config location**
   ```
   %APPDATA%\Claude\claude_desktop_config.json
   ```

2. **Add to mcpServers**
   ```json
   "custom-agents": {
     "command": "python",
     "args": [
       "C:\\path\\to\\mcp_server_agents.py"
     ]
   }
   ```

3. **Restart Claude Desktop**

### Linux Setup

1. **Config location**
   ```bash
   ~/.config/Claude/claude_desktop_config.json
   ```

2. **Add MCP server entry**
   ```json
   "custom-agents": {
     "command": "python",
     "args": [
       "/home/labuser/Desktop/AI agent/mcp_server_agents.py"
     ]
   }
   ```

3. **Restart Claude**

---

## Using MCP in Claude Desktop

Once configured, Claude can automatically discover and use your agents.

### Example 1: Use Logistics Agent
```
User: Check the status of shipment SHIP-8842

Claude sees available tools:
  ✓ logistics_lookup_shipment
  ✓ logistics_get_estimated_delivery
  ✓ insurance_get_claim_status
  ✓ banking_transfer_funds

Claude: "I'll look up that shipment for you"
[Calls: lookup_shipment(shipment_id="SHIP-8842")]
Result: {"status": "in_transit", "current_location": "Chicago, IL", ...}

Claude: "Your shipment is in Chicago and arriving on Aug 2"
```

### Example 2: Multi-Tool (Agent Decides)
```
User: Transfer $200 and show my new balance

Claude: "I'll transfer the funds and check your balance"
[Calls: transfer_funds(...)]
Result: {"status": "success", "transaction_id": "TXN-12345"}

Claude: "Transfer complete. Now checking your balance..."
[Calls: get_account_balance(account_id="ACC-1001")]
Result: {"checking": 1300, "savings": 5200}

Claude: "Done! Your new balances are..."
```

---

## What Gets Exposed

### Tools Available in Claude

```
Logistics Agent:
  ✓ logistics_lookup_shipment(shipment_id: string)
  ✓ logistics_get_estimated_delivery(shipment_id: string)

Insurance Agent:
  ✓ insurance_get_claim_status(claim_id: string)
  ✓ insurance_check_policy_coverage(policy_id: string)

Banking Agent:
  ✓ banking_get_account_balance(account_id: string)
  ✓ banking_transfer_funds(
      account_id: string,
      from_account: string,
      to_account: string,
      amount: number
    )
```

Claude knows the schema for each tool and validates arguments.

---

## Configuration Explained

### claude_desktop_config.json

```json
{
  "mcpServers": {
    "custom-agents": {
      "command": "python",           # Use Python to run
      "args": [
        "/path/to/mcp_server_agents.py"  # Run this script
      ]
    }
  }
}
```

### How It Works

1. Claude Desktop starts the MCP server (runs `mcp_server_agents.py`)
2. Server listens on stdin for MCP requests
3. Claude sends: "list all tools"
4. Server responds: [all available tools]
5. Claude discovers tools automatically
6. When Claude wants to call a tool:
   - Claude sends: `{"type": "execute_tool", "tool": "...", "args": {...}}`
   - Server executes and responds
7. Claude includes result in conversation

---

## MCP Server Implementation

The `mcp_server_agents.py` server:

```python
class MCPAgentServer:
    def handle_request(request):
        if request["type"] == "list_tools":
            return all_available_tools()
        elif request["type"] == "execute_tool":
            return execute_tool(request["tool"], request["args"])
        elif request["type"] == "run_agent":
            return run_agent(request)
```

Supports:
- **list_tools** – Discover all agent tools
- **execute_tool** – Call individual tool (e.g., lookup_shipment)
- **list_agents** – See all agents
- **run_agent** – Run full agent with query

---

## Troubleshooting

### "MCP Server not found"
- ✓ Check config file exists and is valid JSON
- ✓ Check path to `mcp_server_agents.py` is correct
- ✓ Restart Claude Desktop (⌘Q)

### "Python not found"
- Ensure Python 3.10+ is installed
- Check `python --version` works in terminal
- Use full path: `/usr/bin/python3` instead of `python`

### Tools don't appear
- Open Inspector in Claude (⌘⇧I)
- Look for MCP server connection logs
- Check if server started properly

### Tool call fails
- Verify IDs are correct (SHIP-8842, CLM-3321, ACC-1001)
- Check server logs for errors
- Run `mcp_server_agents.py` directly to test

---

## Manual Testing (Without Claude Desktop)

Test the MCP server directly:

```bash
cd "/home/labuser/Desktop/AI agent"

# Run the server
python mcp_server_agents.py

# In another terminal, send requests
echo '{"type": "list_tools"}' | python mcp_server_agents.py

echo '{"type": "execute_tool", "tool": "logistics_lookup_shipment", "args": {"shipment_id": "SHIP-8842"}}' | python mcp_server_agents.py

echo '{"type": "run_agent", "agent": "logistics", "query": "Where is SHIP-8842?"}' | python mcp_server_agents.py
```

---

## Adding More Tools

### Step 1: Define Handler
```python
def my_tool(param1: str) -> dict:
    return {"result": "..."}
```

### Step 2: Create Tool Object
```python
Tool(
    name="my_tool",
    description="What it does",
    input_schema={...},
    handler=my_tool,
)
```

### Step 3: Add to Agent
```python
AGENTS_CONFIG["my_agent"]["tools"].append(tool)
```

### Step 4: Restart Claude Desktop
Tools automatically appear!

---

## Example: Real-World Usage

### Setup
1. Add MCP server to Claude Desktop config
2. Restart Claude
3. Tools are automatically discovered

### Usage in Claude
```
User: "Can you help with my logistics?"

Claude: "I can help! I have access to these tools:
  • Shipment lookup
  • Delivery estimates
  
What would you like to know?"

User: "Where's my package SHIP-8842?"

Claude: [Auto-calls lookup_shipment tool]
"Your package is in Chicago, arriving tomorrow!"
```

---

## Advanced: Multiple MCP Servers

You can have multiple MCP servers in Claude:

```json
{
  "mcpServers": {
    "agents": {
      "command": "python",
      "args": ["/path/to/mcp_server_agents.py"]
    },
    "database": {
      "command": "npx",
      "args": ["@modelcontextprotocol/server-sqlite", "db.sqlite"]
    },
    "filesystem": {
      "command": "npx",
      "args": ["@modelcontextprotocol/server-filesystem", "/"]
    },
    "github": {
      "command": "npx",
      "args": ["@modelcontextprotocol/server-github"],
      "env": {"GITHUB_PERSONAL_ACCESS_TOKEN": "..."}
    }
  }
}
```

All tools from all servers available to Claude!

---

## Resources

- **MCP Spec**: https://modelcontextprotocol.io/
- **Server Directory**: https://github.com/modelcontextprotocol/servers
- **Claude Desktop Docs**: https://support.anthropic.com/

---

## Next Steps

1. ✅ Copy config to Claude Desktop
2. ✅ Restart Claude
3. ✅ Start using agents through Claude
4. ✅ Add more tools as needed
5. ✅ Combine with other MCP servers

---

**Ready?** Follow the "Setup" section above for your OS! 🚀
