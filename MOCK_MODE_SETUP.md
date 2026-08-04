# ClaimFlow AI - Mock Mode Setup Guide

This guide explains how to run ClaimFlow AI for testing **without an Anthropic API key**.

## ⚡ Quick Start (Recommended)

### For Testing Without Real API Key:

```bash
# 1. Clone/pull the repository
git clone <repo-url>
cd capstone

# 2. Run the setup script (handles everything automatically)
bash setup_mock.sh

# 3. Open the dashboard
open http://localhost:8501
# OR: http://localhost:8501 in your browser
```

That's it! The system is ready to test with mock responses. ✅

---

## 📋 What the setup script does:

1. ✅ Creates `.env` file from `.env.example`
2. ✅ Enables `MOCK_MODE=true` in `.env`
3. ✅ Installs Python dependencies
4. ✅ Starts PostgreSQL database
5. ✅ Starts FastAPI backend (http://localhost:8000)
6. ✅ Starts Streamlit dashboard (http://localhost:8501)

---

## 🎭 Understanding Mock Mode

### What is Mock Mode?

Mock mode allows you to test the system **without a real Anthropic API key**. The agents will:
- Process claims using simulated responses
- Still go through all 4 stages (Intake → Policy → Fraud → Decision)
- Store results in the database
- Provide realistic-looking analysis

### How to Enable Mock Mode:

In `.env`, set:
```bash
MOCK_MODE=true
ANTHROPIC_API_KEY=sk-your-key-here  # Placeholder is OK with MOCK_MODE=true
```

### How to Disable Mock Mode (Use Real API):

In `.env`, set:
```bash
MOCK_MODE=false
ANTHROPIC_API_KEY=sk-xxxxxxxxxxxxx  # Your actual Anthropic API key
```

---

## 🚀 Manual Setup (if you prefer)

If you don't want to use the script:

```bash
# 1. Copy .env template
cp .env.example .env

# 2. Enable mock mode
echo "MOCK_MODE=true" >> .env

# 3. Install dependencies
pip install -r requirements.txt

# 4. Start PostgreSQL
sudo systemctl start postgresql

# 5. Create database
sudo -u postgres createdb claimflow -O claimflow

# 6. Start API (Terminal 1)
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 7. Start Dashboard (Terminal 2)
streamlit run dashboard/streamlit_app.py --server.headless true

# 8. Open dashboard
open http://localhost:8501
```

---

## 💡 Testing the System

### Example 1: Submit a Claim via Dashboard
```
1. Open http://localhost:8501
2. Click "Submit a Claim" tab
3. Fill in the form:
   - Name: John Smith
   - Policy: POL-2024-001
   - Description: Car accident
   - Amount: 10000
4. Click "Submit Claim & Start Processing"
5. See claim processed by 4 agents
```

### Example 2: Submit a Claim via API
```bash
curl -X POST http://localhost:8000/claims \
  -H "Content-Type: application/json" \
  -d '{
    "claimant_name": "Jane Doe",
    "policy_number": "POL-2024-002",
    "incident_description": "Home water damage",
    "claim_amount": 25000
  }'
```

### Example 3: View All Claims
```bash
curl http://localhost:8000/claims | python -m json.tool
```

---

## 🔑 Getting a Real API Key (Optional)

If you want to use real Claude responses instead of mock:

1. Go to https://console.anthropic.com/keys
2. Create/copy your API key
3. Update `.env`:
   ```bash
   MOCK_MODE=false
   ANTHROPIC_API_KEY=sk-your-actual-key
   ```
4. Restart the API:
   ```bash
   pkill -f uvicorn
   python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```

---

## 🛠️ Troubleshooting

### Dashboard won't load
```bash
# Check if Streamlit is running
curl -I http://localhost:8501

# Check logs
tail -50 /tmp/streamlit.log
```

### API returns "API Key not set" even with MOCK_MODE=true
```bash
# Restart the API to reload .env
pkill -f uvicorn
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Database connection failed
```bash
# Start PostgreSQL
sudo systemctl start postgresql

# Create database if missing
sudo -u postgres createdb claimflow -O claimflow
```

### Want to clear all test data
```bash
# Drop and recreate database
sudo -u postgres dropdb claimflow
sudo -u postgres createdb claimflow -O claimflow
```

---

## 📌 Key Files

- **`.env`** - Configuration (git-ignored, won't be committed)
- **`setup_mock.sh`** - Automated setup script
- **`app/config.py`** - Settings including `mock_mode`
- **`claude_framework.py`** - Mock mode logic for agents
- **`dashboard/streamlit_app.py`** - Web UI

---

## 🔐 Security Note

**Important:** The `.env` file is git-ignored and will NOT be committed. This is intentional:
- Keeps your API keys safe ✅
- Prevents secrets in version control ✅
- Each developer has their own `.env` ✅

Every time you clone or use this repo, you need to:
1. Copy `.env.example` to `.env`
2. Set `MOCK_MODE=true` OR add your real API key

---

## 📊 URLs After Startup

- **Dashboard:** http://localhost:8501
- **API:** http://localhost:8000
- **API Docs:** http://localhost:8000/docs
- **Health Check:** http://localhost:8000/health

---

## ✅ Verification

After running `setup_mock.sh` or manual setup, verify everything works:

```bash
# Check API
curl http://localhost:8000/health
# Should return: {"status":"ok",...}

# Check Dashboard
curl -I http://localhost:8501
# Should return: HTTP/1.1 200 OK

# Test a claim submission
curl -X POST http://localhost:8000/claims \
  -H "Content-Type: application/json" \
  -d '{"claimant_name":"Test","policy_number":"POL-TEST","incident_description":"Test","claim_amount":100}'
# Should return: JSON with claim details
```

---

## Next Steps

1. ✅ Run `bash setup_mock.sh`
2. ✅ Open http://localhost:8501
3. ✅ Submit test claims
4. ✅ View results in "Claim Details" tab
5. ✅ Check agent traces

Happy testing! 🎉
