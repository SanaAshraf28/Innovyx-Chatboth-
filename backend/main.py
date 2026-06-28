import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Load .env from project root (backend → project root)
load_dotenv(dotenv_path=Path(__file__).parent.parent / ".env")

import firebase_admin_setup
import ingest
import rag
import store
from auth import get_current_user


@asynccontextmanager
async def lifespan(app: FastAPI):
    firebase_admin_setup.init_firebase()
    ingest.run()
    yield


app = FastAPI(title="Teaching Chatbot", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class QueryRequest(BaseModel):
    question: str
    session_id: Optional[str] = None


@app.post("/query")
async def query_endpoint(body: QueryRequest, user: dict = Depends(get_current_user)):
    if not body.question.strip():
        raise HTTPException(status_code=400, detail="question cannot be empty")

    uid = user["uid"]
    session_id = body.session_id or str(uuid.uuid4())

    # Save the user's question
    store.save_message(uid, session_id, "user", body.question, [])

    # Generate answer
    answer_text, sources = rag.answer(body.question)

    # Save the assistant's answer
    store.save_message(uid, session_id, "assistant", answer_text, sources)

    return {"answer": answer_text, "sources": sources, "session_id": session_id}


@app.get("/chats")
async def list_chats(user: dict = Depends(get_current_user)):
    return store.list_sessions(user["uid"])


@app.get("/chats/{session_id}")
async def get_chat(session_id: str, user: dict = Depends(get_current_user)):
    session = store.get_session(user["uid"], session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return session


@app.get("/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8080, reload=True)
