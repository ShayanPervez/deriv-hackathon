#!/bin/bash

echo "======================================"
echo "UAE Labor Law AI Assistant"
echo "======================================"
echo ""

# Check if .env exists
if [ ! -f .env ]; then
    echo "Creating .env file from template..."
    cp .env.example .env
    echo "⚠️  Please edit .env and add your HuggingFace token!"
    echo ""
fi

# Start Flask API in background
echo "Starting Flask API server..."
python api.py &
API_PID=$!
echo "Flask API started (PID: $API_PID)"
echo ""

# Wait for API to be ready
echo "Waiting for API to be ready..."
sleep 3
echo ""

# Start Streamlit
echo "Starting Streamlit UI..."
streamlit run streamlit_app.py

# Cleanup on exit
kill $API_PID 2>/dev/null
