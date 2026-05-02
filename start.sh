#!/bin/bash

echo "🚀 Starting Chatbot App..."
echo ""

# Check if .env exists in backend
if [ ! -f backend/.env ]; then
    echo "⚠️  Warning: backend/.env not found!"
    echo "Please create backend/.env with your GEMINI_API_KEY"
    echo "Example: GEMINI_API_KEY=your_api_key_here"
    exit 1
fi

# Start backend
echo "📦 Starting FastAPI backend..."
cd backend
source venv/bin/activate 2>/dev/null || echo "Note: Virtual environment not activated"
uvicorn app.main:app --reload &
BACKEND_PID=$!
cd ..

# Wait for backend to start
sleep 3

# Start frontend
echo "🎨 Starting Next.js frontend..."
cd frontend
npm run dev &
FRONTEND_PID=$!
cd ..

echo ""
echo "✅ Both servers are starting!"
echo "📍 Backend: http://localhost:8000"
echo "📍 Frontend: http://localhost:3000"
echo ""
echo "Press Ctrl+C to stop both servers"

# Wait for Ctrl+C
trap "kill $BACKEND_PID $FRONTEND_PID; exit" INT
wait
