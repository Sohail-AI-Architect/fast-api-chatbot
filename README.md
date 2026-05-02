# Chatbot App

Full-stack chatbot application with FastAPI backend and Next.js frontend.

## Backend Setup

1. Navigate to backend directory:
```bash
cd backend
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Create `.env` file with your Gemini API key:
```
GEMINI_API_KEY=your_actual_api_key_here
```

5. Run the backend:
```bash
uvicorn app.main:app --reload
```

Backend will run on http://localhost:8000

## Frontend Setup

1. Navigate to frontend directory:
```bash
cd frontend
```

2. Install dependencies (if not already done):
```bash
npm install
```

3. Run the development server:
```bash
npm run dev
```

Frontend will run on http://localhost:3000

## Usage

1. Start the backend server first
2. Start the frontend server
3. Open http://localhost:3000 in your browser
4. Start chatting with the AI!

## Project Structure

```
chatbot-app/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── routes/
│   │   │   └── chat.py
│   │   ├── services/
│   │   │   └── gemini.py
│   │   └── schemas/
│   │       └── chat.py
│   ├── .env
│   └── requirements.txt
│
└── frontend/
    ├── app/
    │   ├── page.tsx
    │   └── api/
    │       └── chat/route.ts
    ├── components/
    │   └── ChatBox.tsx
    └── types/
        └── chat.ts
```
# fast-api-chatbot
