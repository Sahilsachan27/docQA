# DocQA — AI-Powered Document & Multimedia Q&A Application

An intelligent full-stack web application that allows users to upload PDF documents, audio, and video files, then interact with an AI-powered chatbot to ask questions, generate summaries, and navigate media content using timestamps.

## 🚀 Features

### Core Features
- **File Upload** — Upload PDFs, audio (MP3, WAV, FLAC), and video (MP4, MKV, WebM) files
- **AI Chatbot** — Ask questions about uploaded documents and get contextual answers
- **Content Summarization** — Auto-generate summaries of any uploaded file
- **Timestamps** — Audio/video files are transcribed with word-level timestamps
- **Play Button** — Click timestamps in chat to jump to relevant audio/video segments

### Bonus Features
- **FAISS Vector Search** — Semantic search using FAISS + HuggingFace embeddings
- **Streaming Responses** — Server-Sent Events (SSE) for real-time chat streaming
- **JWT Authentication** — Multi-user support with JWT access/refresh tokens
- **Chat History** — Persistent Q&A history per document

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Django + Django REST Framework |
| LLM | Groq API (Llama 3.3 70B) |
| Transcription | OpenAI Whisper (local) |
| Embeddings | HuggingFace `all-MiniLM-L6-v2` |
| Vector Search | FAISS |
| Database | MongoDB (pymongo) + SQLite (Django auth) |
| Frontend | React 18 + Vite + Tailwind CSS v3 |
| DevOps | Docker + Docker Compose + GitHub Actions CI/CD |
| Testing | pytest (95%+ coverage target) |

## 📁 Project Structure

```
├── backend/
│   ├── config/          # Django settings, URLs, WSGI/ASGI
│   ├── core/            # MongoDB connection, custom exceptions
│   ├── apps/
│   │   ├── documents/   # File upload, PDF/media processing, FAISS indexing
│   │   ├── chat/        # AI Q&A, streaming, chat history
│   │   └── users/       # JWT authentication
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/         # Axios client with JWT interceptors
│   │   ├── context/     # Auth context
│   │   ├── components/  # Upload, Chat, Player, Summary
│   │   └── pages/       # Home, Dashboard, Login, Register
│   └── Dockerfile
├── docker-compose.yml
├── .github/workflows/ci.yml
└── README.md
```

## 🏗️ Setup & Installation

### Prerequisites
- Python 3.11+
- Node.js 20+
- MongoDB (or use Docker)
- ffmpeg (for audio/video processing)

### Environment Variables

Copy the example env file and fill in your values:

```bash
cp .env.example .env
```

Required variables:
```
GROQ_API_KEY=your_groq_api_key
MONGODB_URI=mongodb://localhost:27017
MONGODB_NAME=docqa
DJANGO_SECRET_KEY=your-secret-key
```

Get a free Groq API key at [console.groq.com](https://console.groq.com).

### Option 1: Docker Compose (Recommended)

```bash
docker-compose up --build
```

This starts:
- **Backend**: http://localhost:8000
- **Frontend**: http://localhost:5173
- **MongoDB**: localhost:27017

### Option 2: Manual Setup

#### Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

#### Frontend
```bash
cd frontend
npm install
npm run dev
```

## 📡 API Documentation

### Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/auth/register/` | Register new user |
| POST | `/api/auth/login/` | Login (returns JWT) |
| POST | `/api/auth/refresh/` | Refresh JWT token |
| GET | `/api/auth/profile/` | Get user profile |

### Documents
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/documents/upload/` | Upload file |
| GET | `/api/documents/` | List documents |
| GET | `/api/documents/{id}/` | Document detail |
| DELETE | `/api/documents/{id}/` | Delete document |
| GET | `/api/documents/{id}/summary/` | Get summary |
| GET | `/api/documents/{id}/timestamps/` | Get timestamps |

### Chat
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/chat/` | Ask question |
| GET | `/api/chat/stream/?doc_id=X&q=Y` | SSE streaming |
| GET | `/api/chat/history/{doc_id}/` | Chat history |

## 🧪 Testing

```bash
cd backend
pytest --cov=apps --cov=core --cov-report=term-missing --cov-fail-under=95 -v
```

## 🚢 CI/CD

GitHub Actions pipeline (`.github/workflows/ci.yml`):
1. **Backend Tests** — Lint + pytest with 95% coverage gate
2. **Frontend Build** — Validates production build
3. **Docker Build** — Builds backend and frontend images

## 📐 Architecture

```
User → React Frontend → Django REST API → LangChain RAG Pipeline
                                       ↗ FAISS (Vector Search)
                                       ↗ Groq LLM (Answers)
                                       ↗ Whisper (Transcription)
                                       ↗ MongoDB (Storage)
```

## 📄 License

MIT
