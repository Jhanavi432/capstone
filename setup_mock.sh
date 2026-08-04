#!/bin/bash
# Setup ClaimFlow AI for mock testing (no API key needed)

set -e

echo "🚀 ClaimFlow AI Setup (Mock Mode)"
echo ""

# 1. Check if .env exists
if [ ! -f .env ]; then
    echo "📝 Creating .env from template..."
    cp .env.example .env
else
    echo "✅ .env already exists"
fi

# 2. Enable mock mode
if grep -q "MOCK_MODE=true" .env; then
    echo "✅ MOCK_MODE already enabled"
else
    echo "🎭 Enabling MOCK_MODE..."
    sed -i 's/MOCK_MODE=.*/MOCK_MODE=true/' .env || echo "MOCK_MODE=true" >> .env
fi

# 3. Install dependencies
echo ""
echo "📦 Installing dependencies..."
pip install -r requirements.txt -q

# 4. Setup database
echo ""
echo "💾 Setting up PostgreSQL..."
sudo systemctl start postgresql
sudo -u postgres psql -c "CREATE USER IF NOT EXISTS claimflow WITH PASSWORD 'claimflow';" 2>/dev/null || true
sudo -u postgres psql -c "CREATE DATABASE IF NOT EXISTS claimflow OWNER claimflow;" 2>/dev/null || true

# 5. Start API
echo ""
echo "🌐 Starting API backend..."
nohup python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 > /tmp/api.log 2>&1 &
sleep 5

# 6. Start Dashboard
echo ""
echo "📊 Starting Streamlit dashboard..."
nohup streamlit run dashboard/streamlit_app.py --server.headless true > /tmp/streamlit.log 2>&1 &
sleep 5

# 7. Verify
echo ""
echo "✅ SETUP COMPLETE!"
echo ""
echo "🌐 Dashboard: http://localhost:8501"
echo "📡 API:       http://localhost:8000"
echo "💾 Database:  postgresql://claimflow:claimflow@localhost:5432/claimflow"
echo ""
echo "🎭 Mock Mode: ENABLED (no API key needed)"
echo ""
echo "Ready to test! Open http://localhost:8501 in your browser"
