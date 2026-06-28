# Teaching Chatbot — RAG-Powered Learning Assistant

A retrieval-augmented generation (RAG) chatbot that lets students ask questions about uploaded learning material (PDFs) and receive accurate, source-cited answers. Built with FastAPI, React, OpenAI, Pinecone, and Firebase.

---

## How It Works

1. **Ingestion** — On startup, the backend scans `Files/` for PDFs. Any new file is chunked, embedded via OpenAI (`text-embedding-3-small`), and stored in Pinecone. Already-ingested files are skipped.
2. **Query** — When a student asks a question, the backend embeds the question, retrieves the top-5 matching chunks from Pinecone, and passes them as context to GPT-4o, which generates a grounded answer with page citations.
3. **Auth** — Users sign up / sign in via Firebase Authentication. Every API request carries a Firebase ID token that the backend verifies before responding.
4. **History** — Conversations are stored per-user in Firestore and surfaced in the sidebar so users can resume previous sessions.

```
Student question
      │
      ▼
 Embed question (OpenAI)
      │
      ▼
 Search Pinecone (top-5 chunks)
      │
      ▼
 GPT-4o answers using retrieved context
      │
      ▼
 Answer + page sources → saved to Firestore → returned to UI
```

---

## Tech Stack

| Layer       | Technology                          |
|-------------|-------------------------------------|
| Frontend    | React 18, Vite, Axios               |
| Backend     | Python 3.13, FastAPI, Uvicorn       |
| Embeddings  | OpenAI `text-embedding-3-small`     |
| LLM         | OpenAI `gpt-4o`                     |
| Vector DB   | Pinecone                            |
| Auth        | Firebase Authentication             |
| Storage     | Cloud Firestore                     |
| PDF parsing | PyMuPDF                             |

---

## File Structure

```
Teaching Chatbot/
├── .env                        # API keys and config (never commit this)
├── .env.example                # Template — copy to .env and fill in values
├── pyproject.toml              # Python project metadata and dependencies (uv)
├── uv.lock                     # Pinned dependency versions (commit this)
├── Files/                      # Drop PDFs here to be ingested on next startup
│
├── backend/
│   ├── main.py                 # FastAPI app, routes (/query, /chats, /health)
│   ├── ingest.py               # PDF → chunks → embeddings → Pinecone
│   ├── rag.py                  # Embed question, retrieve from Pinecone, call GPT-4o
│   ├── store.py                # Firestore read/write for chat history
│   ├── auth.py                 # FastAPI dependency: verifies Firebase ID tokens
│   ├── firebase_admin_setup.py # Initialises Firebase Admin SDK on startup
│   └── firebase-service-account.json  # Firebase service account (never commit)
│
└── frontend/
    ├── vite.config.js          # Vite config + proxy rules to backend
    ├── index.html
    └── src/
        ├── firebase.js         # Firebase app + auth instance
        ├── AuthContext.jsx     # React context: tracks signed-in user
        ├── App.jsx             # Root component, auth gate, layout
        ├── App.css             # Global styles
        ├── main.jsx            # React entry point
        ├── components/
        │   ├── Chat.jsx        # Message thread + send form
        │   └── ChatHistory.jsx # Sidebar: past sessions
        └── pages/
            └── LoginPage.jsx   # Sign in / sign up form
```

---

## Prerequisites

Before setting up locally you need:

- **uv** — Python package manager ([astral.sh/uv](https://docs.astral.sh/uv/))
- **Node.js 18+** — for the frontend
- **OpenAI** — API key with access to `text-embedding-3-small` and `gpt-4o`
- **Pinecone** — A free account with an index created (dimension: `512`, metric: `cosine`)
- **Firebase** — A project with Authentication (Email/Password) and Firestore enabled, plus a downloaded service account JSON

---

## Local Setup

### 1. Clone and enter the project

```bash
git clone <repo-url>
cd "Teaching Chatbot"
```

### 2. Install uv

```bash
# macOS / Linux
brew install uv

# or via the official installer
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### 3. Configure environment variables

```bash
cp .env.example .env
```

Open `.env` and fill in your values:

```env
# OpenAI
OPENAI_API_KEY=sk-...

# Pinecone
PINECONE_API_KEY=pcsk_...
PINECONE_ENVIRONMENT=us-east-1
PINECONE_INDEX=your-index-name

# Firebase
FIREBASE_SERVICE_ACCOUNT=./backend/firebase-service-account.json
```

### 4. Add the Firebase service account

Download the service account JSON from **Firebase Console → Project Settings → Service Accounts → Generate new private key** and save it as:

```
backend/firebase-service-account.json
```

### 5. Add learning material

Drop one or more PDF files into the `Files/` directory. They will be automatically ingested the first time the backend starts.

### 6. Set up and start the backend

```bash
# From the project root — creates .venv and installs all dependencies
uv sync

# Start the backend
cd backend
uv run uvicorn main:app --reload --port 8080
```

On first run you will see ingestion logs as the PDFs are processed and uploaded to Pinecone. Subsequent starts skip already-ingested files.

Expected output:
```
[firebase] Initialized with service account: firebase-service-account.json
[ingest] Extracting text from handbook.pdf...
[ingest] Upserting 90 vectors to Pinecone...
INFO: Application startup complete.
```

### 7. Set up and start the frontend

In a separate terminal:

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173** in your browser.

---

## Managing Dependencies (uv)

```bash
# Add a new package
uv add some-package

# Remove a package
uv remove some-package

# Sync after pulling (e.g. a teammate added a dependency)
uv sync
```

`uv.lock` is committed to the repo so every developer installs the exact same versions.

---

## Firebase Setup (one-time)

1. Go to [console.firebase.google.com](https://console.firebase.google.com) and create a project.
2. **Authentication** → Get started → Enable **Email/Password** sign-in.
3. **Firestore Database** → Create database → Start in test mode → choose a region.
   - Note the **Database ID** (e.g. `chatbot-db`). If it is not `(default)`, update line 8 of `backend/store.py`:
     ```python
     return admin_firestore.client(database_id="your-database-id")
     ```
4. **Project Settings → Service Accounts** → Generate new private key → save as `backend/firebase-service-account.json`.
5. **Project Settings → General → Your apps** → Add a Web app → copy the `firebaseConfig` object into `frontend/src/firebase.js`.

---

## Pinecone Setup (one-time)

1. Create a free account at [pinecone.io](https://pinecone.io).
2. Create an index with:
   - **Dimensions**: `512`
   - **Metric**: `cosine`
3. Copy the index name into `.env` as `PINECONE_INDEX`.
4. Copy the API key into `.env` as `PINECONE_API_KEY`.

---

## Adding New Learning Material

1. Drop a PDF into the `Files/` directory.
2. Restart the backend — it will detect the new file and ingest it automatically.
3. No frontend changes needed.

---

## API Reference

| Method | Endpoint            | Auth required | Description                          |
|--------|---------------------|---------------|--------------------------------------|
| GET    | `/health`           | No            | Health check                         |
| POST   | `/query`            | Yes           | Ask a question, get an answer        |
| GET    | `/chats`            | Yes           | List the user's past sessions        |
| GET    | `/chats/{session_id}` | Yes         | Get full message history for a session |

All authenticated endpoints expect a Firebase ID token as a `Bearer` token in the `Authorization` header.

---

## Common Issues

**`ModuleNotFoundError` on startup**
Run uvicorn from inside the `backend/` directory, not the project root:
```bash
cd backend && uv run uvicorn main:app --reload --port 8080
```

**`FIREBASE_SERVICE_ACCOUNT env var not set`**
The `.env` file is not being found. Make sure it exists at the project root (next to `backend/` and `frontend/`).

**`The database (default) does not exist`**
Your Firestore database has a custom ID. Update `backend/store.py` line 8 to pass `database_id="your-id"`.

**Chat returns "couldn't find relevant information"**
The Pinecone namespace may not match. Check `rag.py` and `ingest.py` — both `NAMESPACE` constants must point to the namespace that contains your vectors.

**`ECONNREFUSED` in the Vite terminal**
The backend is not running. Start it with `uv run uvicorn main:app --reload --port 8080` from the `backend/` directory.
