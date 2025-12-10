#!/bin/bash

# Identity Detection Demo Startup Script
# This script sets up and starts the demo environment

set -e  # Exit on error

echo "🚀 Starting Identity Detection Demo..."
echo ""

# Check if .env exists
if [ ! -f .env ]; then
    echo "⚠️  .env file not found!"
    if [ -f .env.example ]; then
        echo "📝 Copying .env.example to .env..."
        cp .env.example .env
        echo "⚠️  Please edit .env and add your OPENAI_API_KEY"
        echo "   Then run this script again."
        exit 1
    else
        echo "❌ No .env.example found. Please create .env with OPENAI_API_KEY"
        exit 1
    fi
fi

# Check if OPENAI_API_KEY is set
source .env
if [ -z "$OPENAI_API_KEY" ]; then
    echo "❌ OPENAI_API_KEY not set in .env file"
    echo "   Please edit .env and add your OpenAI API key"
    exit 1
fi

# Start Docker Compose
echo "🐳 Starting FalkorDB with Docker Compose..."
docker-compose up -d

# Wait for FalkorDB to be ready
echo "⏳ Waiting for FalkorDB to be ready..."
sleep 3

# Activate virtual environment from root folder
if [ -d "../../venv" ]; then
    echo "✅ Activating virtual environment from root..."
    source ../../venv/bin/activate
    pip install -r requirements.txt
elif [ -d "../../.venv" ]; then
    echo "✅ Activating virtual environment from root..."
    source ../../.venv/bin/activate
    pip install -r requirements.txt
else
    echo "❌ Virtual environment not found at root folder"
    echo "   Please create it first: python3 -m venv venv"
    exit 1
fi

# Check if dependencies are installed
if ! python -c "import openai" 2>/dev/null; then
    echo "📥 Installing dependencies..."
    pip install -r requirements.txt
fi

echo ""
echo "✅ Environment ready!"
echo ""
echo "🎯 Starting server in background..."
python server.py > server.log 2>&1 &
SERVER_PID=$!
echo "   Server PID: $SERVER_PID"
echo "   Logs: tail -f server.log"

# Wait for server to start
echo "⏳ Waiting for server to start..."
sleep 5

# Check if server is running
if ! ps -p $SERVER_PID > /dev/null; then
    echo "❌ Server failed to start. Check server.log for errors."
    exit 1
fi

echo ""
echo "✅ Server started successfully!"
echo ""
echo "🌐 FalkorDB Browser: http://localhost:7301"
echo "🌐 API Documentation: http://localhost:8001/docs"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "📋 Demo Questions (copy from demo_questions.txt):"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
cat demo_questions.txt | head -n 12
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "🎬 Starting interactive demo..."
echo "   (Press Ctrl+C to exit)"
echo ""

# Start demo.py
python demo.py

# Cleanup on exit
echo ""
echo "🧹 Cleaning up..."
kill $SERVER_PID 2>/dev/null || true
echo "✅ Demo stopped"
