#!/bin/bash
# =============================================================================
# fin-agents deployment script
# Run this on any Linux/Mac server to install and start all agents
# =============================================================================

set -e

echo "=== fin-agents deployment ==="

# 1. Install Python deps
echo "Installing dependencies..."
pip install -r requirements.txt -q

# 2. Check .env exists
if [ ! -f .env ]; then
    echo "ERROR: .env file not found. Copy .env.example and fill in your tokens."
    exit 1
fi

# 3. Build knowledge base if not already built
if [ ! -d knowledge/buffett/vectordb ]; then
    echo "Building Buffett knowledge base (first run only — takes ~2 min)..."
    python knowledge/download_buffett.py
    python knowledge/scrape_buffett.py
else
    echo "Knowledge base already built. Skipping."
fi

# 4. Create memory dir
mkdir -p memory

# 5. Start agents with pm2 if available, else nohup
if command -v pm2 &> /dev/null; then
    echo "Starting agents with pm2..."
    pm2 delete fin-agents 2>/dev/null || true
    pm2 start main.py --name fin-agents --interpreter python3 --log logs/main.log
    pm2 save
    echo "Agents running via pm2. Use 'pm2 logs fin-agents' to monitor."
else
    echo "pm2 not found. Starting with nohup..."
    mkdir -p logs
    nohup python -u main.py > logs/main.log 2>&1 &
    echo $! > logs/main.pid
    echo "Agents running in background. PID: $(cat logs/main.pid)"
    echo "Logs: tail -f logs/main.log"
fi

echo "=== Deployment complete ==="
