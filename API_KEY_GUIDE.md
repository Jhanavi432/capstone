# API Key Management Guide

Complete guide to securely managing API keys for Claude, Gemini, and GitHub.

## Quick Start

### Option 1: Using the Web UI (Easiest)

```bash
# Install dependency
pip install python-dotenv

# Run the UI
streamlit run streamlit_api_manager.py
```

Then:
1. Go to **📋 Manage Keys** tab
2. Paste your Claude API key
3. Click **Save Key**
4. Done! Your scripts can now use it.

### Option 2: Using CLI

```bash
# Set key
python api_key_manager.py set ANTHROPIC_API_KEY sk-your-key-here

# Validate key
python api_key_manager.py validate ANTHROPIC_API_KEY

# List all keys
python api_key_manager.py list

# Delete key
python api_key_manager.py delete ANTHROPIC_API_KEY
```

### Option 3: Manual (Copy .env.example)

```bash
# Copy template
cp .env.example .env

# Edit .env file with your favorite editor
nano .env

# Add your actual keys:
ANTHROPIC_API_KEY=sk-your-key-here
GEMINI_API_KEY=your-gemini-key
GITHUB_TOKEN=your-github-token
```

---

## Get Your API Keys

### Claude (Anthropic) 🤖

1. Open https://console.anthropic.com/keys
2. Sign up or login
3. Click **+ Create API Key**
4. Copy the key (starts with `sk-`)
5. Paste into the manager

**Cost**: Free tier available, then $0.80-$3 per 1M tokens

### Gemini (Google) 🔮

1. Open https://aistudio.google.com/app/apikeys
2. Sign in with Google
3. Click **+ Create API Key**
4. Copy the key
5. Paste into the manager

**Cost**: Free tier available

### GitHub Token 🐙

1. Open https://github.com/settings/tokens
2. Click **Generate new token (classic)**
3. Select scopes: `repo`, `read:user`
4. Generate token
5. Copy and paste into the manager

**Cost**: Free (for public repos)

---

## How It Works

### Flow

```
1. You paste API key in UI or CLI
    ↓
2. api_key_manager.py saves to .env file
    ↓
3. Scripts load keys from .env using python-dotenv
    ↓
4. Scripts use keys for API calls
    ↓
5. API calls are authenticated
```

### Where Keys Are Stored

```
/home/labuser/Desktop/AI agent/
├── .env                    ← Your actual keys (SECRET!)
├── .env.example            ← Template (safe to share)
└── api_key_manager.py      ← Manager script
```

### Security

✅ **What We Do**
- Store keys locally in `.env`
- Never send keys to external services
- Mask keys in UI display
- `.env` in `.gitignore` (not uploaded to git)

❌ **What NOT to Do**
- Don't commit `.env` to git
- Don't share API keys
- Don't put keys in source code
- Don't upload `.env` to public repos

---

## Using the API Key Manager

### Web UI (Recommended)

```bash
streamlit run streamlit_api_manager.py
```

Features:
- **📋 Manage Keys** – Add, view, delete API keys
- **✅ Validate Key** – Test if key works
- **📊 Status** – See which keys are set
- **📖 Guide** – Help and instructions

### CLI

#### List Keys
```bash
python api_key_manager.py list

Output:
  ✓ ANTHROPIC_API_KEY: sk-xx...xxxx
  ✗ GEMINI_API_KEY: Not set
```

#### Set Key
```bash
python api_key_manager.py set ANTHROPIC_API_KEY sk-your-key-here
```

#### Validate Key
```bash
python api_key_manager.py validate ANTHROPIC_API_KEY

Output:
  ✅ Valid! Model: claude-haiku-4-5-20251001
     Tokens - Input: 8, Output: 7
```

#### Delete Key
```bash
python api_key_manager.py delete ANTHROPIC_API_KEY
```

#### Status (JSON)
```bash
python api_key_manager.py status
```

### Python Code

```python
from api_key_manager import APIKeyManager

manager = APIKeyManager()

# Get key
key = manager.get_key("ANTHROPIC_API_KEY")

# Check if set
if manager.is_key_set("ANTHROPIC_API_KEY"):
    print("Claude key is set!")

# Validate key
result = manager.validate_key("ANTHROPIC_API_KEY")
if result["valid"]:
    print("Key works!")
else:
    print(f"Error: {result['error']}")

# Set key
manager.set_key("ANTHROPIC_API_KEY", "sk-new-key")

# Delete key
manager.delete_key("ANTHROPIC_API_KEY")

# Get status of all keys
status = manager.get_all_keys_status()
print(status)
```

---

## .env File Format

```bash
# Claude API (Required for Claude prototypes)
ANTHROPIC_API_KEY=sk-your-key-here

# Gemini API (Optional, for Gemini prototypes)
GEMINI_API_KEY=your-gemini-key

# GitHub Token (Optional, for GitHub MCP)
GITHUB_TOKEN=your-github-token

# Optional: Database URL
DATABASE_URL=sqlite:///agents.db

# Optional: Debug logging
DEBUG=false
```

---

## Environment Variables

Keys can be loaded from:

1. **`.env` file** (highest priority)
   ```bash
   cp .env.example .env
   # Edit and add your keys
   ```

2. **Environment variables** (exported in terminal)
   ```bash
   export ANTHROPIC_API_KEY=sk-your-key
   python script.py
   ```

3. **System environment** (in ~/.bashrc or ~/.zshrc)
   ```bash
   echo 'export ANTHROPIC_API_KEY=sk-your-key' >> ~/.bashrc
   ```

---

## Using Keys in Your Scripts

### Auto-Load from .env

```python
from api_key_manager import APIKeyManager
from claude_framework import ClaudeAgent

# Manager loads from .env automatically
manager = APIKeyManager()

# Key is already loaded
agent = ClaudeAgent("Logistics", tools=[...])
agent.run("Where is SHIP-8842?")
```

### No Changes Needed!

All existing scripts automatically use the manager:
- `claude_h1_logistics.py` ✅
- `claude_h2_insurance.py` ✅
- `claude_h3_banking.py` ✅
- `streamlit_ui.py` ✅

Just set your keys once, and all scripts can access them!

---

## Troubleshooting

### "ANTHROPIC_API_KEY not set"

**Problem**: Script can't find your key

**Solution**:
```bash
# Option 1: Set in terminal
export ANTHROPIC_API_KEY=sk-your-key

# Option 2: Create .env file
cp .env.example .env
# Edit .env and add your key

# Option 3: Use manager
python api_key_manager.py set ANTHROPIC_API_KEY sk-your-key
```

### "Invalid API key"

**Problem**: Key doesn't work

**Solution**:
```bash
# Verify the key
python api_key_manager.py validate ANTHROPIC_API_KEY

# Get a new key from:
# https://console.anthropic.com/keys
```

### "Permission denied: .env"

**Problem**: Can't edit .env file

**Solution**:
```bash
# Fix permissions
chmod 600 .env

# Or create new one
rm .env
cp .env.example .env
# Edit it
```

### ".env file not found"

**Problem**: Manager can't find .env

**Solution**:
```bash
# Create it
cp .env.example .env

# Or specify path
from api_key_manager import APIKeyManager
manager = APIKeyManager(env_file="/path/to/.env")
```

---

## Best Practices

### ✅ Do

- Use `.env.example` as template
- Keep `.env` in `.gitignore`
- Validate keys after adding them
- Use environment variables in production
- Rotate keys periodically
- Use strong, unique keys
- Store keys securely

### ❌ Don't

- Commit `.env` to git
- Share API keys via email/chat
- Put keys in source code
- Use placeholder keys in production
- Log API keys
- Reuse keys across services
- Leave old keys active

---

## Integration with Scripts

### All Scripts Auto-Load Keys

```bash
# These all work automatically:
python claude_h1_logistics.py          # Loads from .env
python claude_h2_insurance.py          # Loads from .env
python claude_h3_banking.py            # Loads from .env
streamlit run streamlit_ui.py          # Loads from .env
streamlit run streamlit_api_manager.py # Loads from .env
```

### No Code Changes Needed

The `claude_framework.py` already does:
```python
api_key = os.getenv("ANTHROPIC_API_KEY")  # Loads automatically
```

---

## Advanced: Encrypted Storage

For added security, you can encrypt your `.env` file:

```bash
# Install encryption
pip install python-dotenv[cli]

# Encrypt .env
dotenv-vault encrypt

# Your .env is now encrypted!
# .env.vault is created (safe to commit)
```

---

## Files

| File | Purpose |
|------|---------|
| `.env.example` | Template (safe to share) |
| `.env` | Your actual keys (SECRET!) |
| `api_key_manager.py` | CLI tool for managing keys |
| `streamlit_api_manager.py` | Web UI for managing keys |
| `API_KEY_GUIDE.md` | This guide |

---

## Next Steps

1. Get your Claude API key from https://console.anthropic.com/keys
2. Run the manager: `streamlit run streamlit_api_manager.py`
3. Add your key in the **📋 Manage Keys** tab
4. Validate it in the **✅ Validate Key** tab
5. Run any Claude prototype!

---

**Done!** Your API keys are now securely managed. 🔒🚀
