# Quick Start Guide

## Prerequisites
- Python 3.8+
- Node.js 18+
- Google Gemini API Key (get it from https://makersuite.google.com/app/apikey)

## Setup Steps

### 1. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate virtual environment
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create .env file
cp .env.example .env
# Edit .env and add your GEMINI_API_KEY
```

### 2. Frontend Setup

```bash
cd frontend

# Dependencies are already installed
# If needed, run: npm install
```

### 3. Run the Application

**Option 1: Use the startup script (Linux/Mac)**
```bash
./start.sh
```

**Option 2: Manual start**

Terminal 1 (Backend):
```bash
cd backend
source venv/bin/activate
uvicorn app.main:app --reload
```

Terminal 2 (Frontend):
```bash
cd frontend
npm run dev
```

### 4. Access the Application

- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

## Features

✅ Modern chat UI with Tailwind CSS
✅ Real-time messaging
✅ Google Gemini AI integration
✅ TypeScript for type safety
✅ Error handling
✅ Loading states
✅ Responsive design

## Troubleshooting

**Backend won't start:**
- Check if GEMINI_API_KEY is set in backend/.env
- Verify Python dependencies are installed
- Check if port 8000 is available

**Frontend won't start:**
- Run `npm install` in frontend directory
- Check if port 3000 is available
- Verify Node.js version (18+)

**Chat not working:**
- Ensure backend is running first
- Check browser console for errors
- Verify CORS settings in backend/app/main.py
