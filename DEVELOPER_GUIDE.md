# Developer Guide: Understanding the Agent Loop

This guide walks you through the agent loop, line by line, so you understand exactly how the system works.

---

## The Agent Loop: Full Walkthrough

Here's the simplified agent loop from `gemini_framework.py`:

```python
def run(self, user_input: str, max_turns: int = 5) -> str:
    turn_number = 1
    conversation_history = []

    while turn_number <= max_turns:
        # 1. PERCEIVE: Build messages + tool definitions
        tool_defs = self._build_tool_definitions()
        messages = conversation_history + [
            {"role": "user", "parts": [{"text": user_input}]}
        ]

        # 2. SEND TO LLM
        response = self.model.generate_content(
            messages,
            tools=tool_defs,
        )

        # 3. PARSE RESPONSE
        agent_thought = self._extract_text(response)
        tool_calls = self._extract_tool_calls(response)

        # 4. EXECUTE TOOLS
        observations = []
        for call in tool_calls:
            tool_name = call["name"]
            args = call.get("args", {})
            status, result = self.tools[tool_name].execute(args)
            observations.append({
                "tool": tool_name,
                "status": status.value,
                "result": result,
            })

        # 5. LOG TURN
        turn = Turn(turn_number, user_input, agent_thought, ...)
        self.log_turn(turn)

        # 6. CHECK TERMINATION
        if not tool_calls or turn_number >= max_turns:
            return agent_thought

        # 7. UPDATE HISTORY FOR NEXT TURN
        conversation_history.append(...)
        turn_number += 1

    return "Max turns reached."
```

Let's dive into each step:

---

## Step 1: PERCEIVE – Prepare Messages & Tools

```python
tool_defs = self._build_tool_definitions()
messages = conversation_history + [
    {"role": "user", "parts": [{"text": user_input}]}
]
```

### What's happening?

1. **Tool definitions**: Convert your `Tool` objects to Gemini format:
   ```json
   {
     "function_declarations": [
       {
         "name": "lookup_shipment",
         "description": "Look up shipment status",
         "parameters": {
           "type": "OBJECT",
           "properties": {
             "shipment_id": {"type": "string"}
           },
           "required": ["shipment_id"]
         }
       }
     ]
   }
   ```
   This tells Gemini: "I can call `lookup_shipment` with a `shipment_id` string parameter."

2. **Messages**: Build conversation history for context:
   ```python
   [
       {"role": "user", "parts": "Turn 1: Where is my package?"},
       {"role": "model", "parts": "I should look up the shipment..."},
       {"role": "user", "parts": "Tool results: {status: in_transit, ...}"},
       {"role": "user", "parts": "Turn 2: When will it arrive?"},
   ]
   ```
   This is the **multi-turn context**. Gemini remembers previous turns.

### Why multi-turn?

Some queries need follow-up:
- **Turn 1**: "Transfer $200"
  - Agent calls `transfer_funds()` → gets transaction ID
- **Turn 2**: "Show my new balance"
  - Agent calls `get_balance()` → returns updated balance

The history ensures Gemini remembers the transfer from Turn 1.

---

## Step 2: SEND TO LLM – Call Gemini API

```python
response = self.model.generate_content(
    messages,
    tools=tool_defs,
)
```

### What Gemini does:

1. **Reads** all messages + tool definitions
2. **Decides** which tool(s) to call (or if task is done)
3. **Returns**:
   - **Text**: Its reasoning ("I need to look up the shipment...")
   - **Function calls**: Which tools to execute (+ arguments)

### Example response:

```python
response.parts = [
    TextPart("I should look up the shipment status..."),
    FunctionCallPart(
        name="lookup_shipment",
        args={"shipment_id": "SHIP-8842"}
    )
]
```

---

## Step 3: PARSE RESPONSE – Extract Thought & Tool Calls

```python
agent_thought = self._extract_text(response)
tool_calls = self._extract_tool_calls(response)
```

### What's happening?

**Extract text**:
```python
def _extract_text(self, response) -> str:
    if response.parts:
        for part in response.parts:
            if hasattr(part, 'text'):
                return part.text
    return "No response text"
```
Result: `"I should look up the shipment status for SHIP-8842."`

**Extract tool calls**:
```python
def _extract_tool_calls(self, response) -> list[dict]:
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
```
Result:
```python
[
    {
        "name": "lookup_shipment",
        "args": {"shipment_id": "SHIP-8842"}
    }
]
```

---

## Step 4: EXECUTE TOOLS – Run Functions

```python
observations = []
for call in tool_calls:
    tool_name = call["name"]
    args = call.get("args", {})
    
    status, result = self.tools[tool_name].execute(args)
    observations.append({
        "tool": tool_name,
        "status": status.value,
        "result": result,
    })
```

### What's happening?

For each tool call:

1. **Get tool object**: `self.tools["lookup_shipment"]`
2. **Validate arguments** (JSON Schema check):
   ```python
   schema = tool.input_schema  # {"properties": {"shipment_id": ...}, "required": ["shipment_id"]}
   valid, error = tool.validate_input({"shipment_id": "SHIP-8842"})
   ```
3. **Execute the function**:
   ```python
   result = lookup_shipment(shipment_id="SHIP-8842")
   # Returns: {"status": "in_transit", "current_location": "Chicago", ...}
   ```
4. **Catch errors** (if validation fails or function throws):
   ```python
   return ToolStatus.ERROR, {"error": "Invalid shipment ID"}
   ```

### Result:

```python
observations = [
    {
        "tool": "lookup_shipment",
        "status": "success",
        "result": {
            "status": "in_transit",
            "current_location": "Chicago, IL",
            "eta": "2024-08-02"
        }
    }
]
```

---

## Step 5: LOG TURN – Record What Happened

```python
turn = Turn(
    turn_number=1,
    user_input="Where is my package SHIP-8842?",
    agent_thought="I should look up the shipment status...",
    tool_calls=[{"name": "lookup_shipment", "args": {...}}],
    observations=[{"tool": "lookup_shipment", "status": "success", ...}],
    final_response="Based on results: in_transit...",
    lm_calls=1,
)
self.log_turn(turn)
```

### Why log?

- **Debugging**: See exactly what the agent did
- **Auditing**: Track which tools were called (compliance)
- **Metrics**: Count LM calls, tool calls, success rates
- **Replay**: Re-run the same query to verify behavior

---

## Step 6: CHECK TERMINATION – Should We Continue?

```python
if not tool_calls or turn_number >= max_turns:
    return agent_thought

if turn_number >= max_turns:
    return "Max turns reached."
```

### When to stop?

1. **Agent didn't call any tools** = task is done
   ```python
   # User: "What time is it?"
   # Gemini: "I don't need to call any tools. It's 3:45 PM."
   # → No tool_calls → STOP
   ```

2. **Reached max turns** = prevent infinite loops
   ```python
   # max_turns=3 means at most 3 perceive→act cycles
   # If after 3 turns agent still working → STOP
   ```

3. **Tool execution failed** = return error message
   ```python
   # Tool validation failed → observations show error
   # But agent might retry → continue to next turn
   ```

---

## Step 7: UPDATE HISTORY – Prepare for Next Turn

```python
conversation_history.append({"role": "user", "parts": [{"text": user_input}]})
conversation_history.append({"role": "model", "parts": response.parts})

obs_text = json.dumps(observations, indent=2)
conversation_history.append({
    "role": "user",
    "parts": [{"text": f"Tool results:\n{obs_text}"}]
})

turn_number += 1
user_input = "Continue with the task, using the results above."
```

### What's happening?

Adding to conversation history:
1. Original user input
2. Agent's previous response (thought + tool calls)
3. Tool results (observations)
4. New instruction: "Continue with the task"

This context is sent to Gemini in the **next turn**, so it remembers:
- What it already tried
- What the results were
- What to do next

---

## Real Example: Multi-Turn Banking

### Setup
- User: "Transfer $200 and show my new balance"
- Tools: `transfer_funds`, `get_balance`

### Turn 1

**Perceive**: Messages + tools sent to Gemini

**Gemini thinks**: "First I'll transfer $200, then check the balance"

**Gemini calls**:
- `transfer_funds(account_id="ACC-1001", amount=200)`

**Execute**:
```python
result = transfer_funds(...)  # → TXN-12345
```

**Observe**:
```python
observations = [{"tool": "transfer_funds", "status": "success", "result": {...}}]
```

**Continue?**: `tool_calls` exists, turn_number=1 < max_turns → **YES, continue**

### Turn 2

**Perceive**: Messages now include:
```
1. Original: "Transfer $200 and show my new balance"
2. Turn 1 response: "I'll transfer first..."
3. Turn 1 results: TXN-12345, success
4. New prompt: "Continue with the task, using the results above."
```

**Gemini thinks**: "Transfer is done. Now I need to show the balance."

**Gemini calls**:
- `get_balance(account_id="ACC-1001")`

**Execute**:
```python
result = get_balance(...)  # → {"checking": 1300, "savings": 5200}
```

**Observe**:
```python
observations = [{"tool": "get_balance", "status": "success", "result": {...}}]
```

**Continue?**: `tool_calls` exists, turn_number=2 < max_turns → **YES, continue**

### Turn 3

**Perceive**: Messages now include:
```
1-4. All from Turn 2
5. Turn 2 response: "Balance updated..."
6. Turn 2 results: checking=$1300, savings=$5200
7. New prompt: "Continue with the task..."
```

**Gemini thinks**: "Balance is shown. Task is complete."

**Gemini calls**: (empty list)

**Continue?**: `tool_calls` is empty → **NO, stop**

**Return**: "Your transfer is complete. New balance: checking=$1300, savings=$5200"

---

## Key Insights

### 1. The Loop is Gemini-Controlled
- You don't decide what tool to call
- **Gemini decides** based on the user query
- Your job is to **execute** what Gemini asks for

### 2. Schema is Critical
- Without schema, Gemini doesn't know what parameters are valid
- With schema, Gemini calls tools correctly + safely
- Invalid calls are caught before execution

### 3. History is Memory
- Each turn, Gemini sees all previous turns
- This lets it do multi-step tasks
- But also increases token usage (cost) for longer conversations

### 4. Termination is Important
- `max_turns` prevents infinite loops
- Breaking when `tool_calls` is empty prevents wasted API calls
- But agent might need multiple turns for complex tasks

### 5. Errors are Graceful
- Tool validation catches bad arguments
- Tool execution can fail and return `ToolStatus.ERROR`
- Errors are logged in observations, not crash
- Agent sees error and can retry or report to user

---

## Testing the Loop (Simulated Mode)

Instead of calling Gemini, use `SimulatedLLM`:

```python
llm = SimulatedLLM()
thought, tool_calls = llm.evaluate(prompt, tools)
```

This uses **keyword matching** instead of LLM:
- Fast (instant)
- Reproducible (same query → same response)
- Free (no API cost)
- Good for testing/learning

The loop logic is identical—only the LLM is different.

---

## Debugging Common Issues

### Agent Doesn't Call Any Tools
```
Likely cause: Agent thinks it doesn't need tools
Solution: Check system_prompt—tell agent to use tools
```

### Agent Calls Wrong Tool
```
Likely cause: Schema is ambiguous or tool description unclear
Solution: Update tool.description and input_schema
```

### Tool Call Fails Validation
```
Likely cause: Agent passing wrong types (e.g., number instead of string)
Solution: Check schema + add error handling in tool handler
```

### Agent Loops Forever (Hits Max Turns)
```
Likely cause: Agent keeps retrying same action
Solution: Lower max_turns, check error messages in observations
```

---

## Next: Add Complexity

Now that you understand the loop, you can:

1. **Add tools**: Define new Tool objects
2. **Add agents**: Create new agents with different tools
3. **Change behavior**: Modify system_prompt for different agent types
4. **Add features**:
   - Permission system ("confirm before executing")
   - Caching ("don't call same tool twice")
   - Cost tracking ("log API usage")
   - Monitoring ("alert if error rate high")

---

## Final Takeaway

The agent loop is **beautiful in its simplicity**:

```
Send to LLM
    ↓
LLM decides what to do
    ↓
You execute what LLM asks
    ↓
Return results to LLM
    ↓
Repeat until done
```

No complex AI. No magic. Just:
1. Format the request
2. Send to LLM
3. Parse the response
4. Execute the functions
5. Return the results

That's it. Everything else is details.

---

## Questions?

- **I don't understand X**: Re-read the section with examples
- **Code is confusing**: Add print statements to trace execution
- **Agent behaves weirdly**: Check the Turn trace (detailed log)
- **Want to extend?**: Look at examples in cli.py

Happy coding! 🚀
