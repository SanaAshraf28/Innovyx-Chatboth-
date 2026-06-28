from datetime import datetime, timezone

from google.cloud import firestore
from firebase_admin import firestore as admin_firestore


def _db() -> firestore.Client:
    return admin_firestore.client(database_id="chatbot-db")


def save_message(uid: str, session_id: str, role: str, content: str, sources: list) -> None:
    """Append a message to a session. Creates the session doc if it doesn't exist."""
    db = _db()
    session_ref = db.collection("users").document(uid).collection("sessions").document(session_id)
    now = datetime.now(timezone.utc)

    message = {
        "role": role,
        "content": content,
        "sources": sources,
        "timestamp": now,
    }

    doc = session_ref.get()
    if not doc.exists:
        # New session — create it with the first user message as title
        title = content[:60] + ("…" if len(content) > 60 else "")
        session_ref.set({
            "title": title,
            "createdAt": now,
            "updatedAt": now,
            "messages": [message],
        })
    else:
        session_ref.update({
            "messages": firestore.ArrayUnion([message]),
            "updatedAt": now,
        })


def list_sessions(uid: str) -> list[dict]:
    """Return sessions for a user ordered by most recently updated."""
    db = _db()
    sessions_ref = (
        db.collection("users")
        .document(uid)
        .collection("sessions")
        .order_by("updatedAt", direction=firestore.Query.DESCENDING)
        .limit(50)
    )
    results = []
    for doc in sessions_ref.stream():
        data = doc.to_dict()
        results.append({
            "session_id": doc.id,
            "title": data.get("title", "Untitled"),
            "updatedAt": data.get("updatedAt").isoformat() if data.get("updatedAt") else None,
        })
    return results


def get_session(uid: str, session_id: str) -> dict | None:
    """Return the full session document (including messages) or None if not found."""
    db = _db()
    doc = (
        db.collection("users")
        .document(uid)
        .collection("sessions")
        .document(session_id)
        .get()
    )
    if not doc.exists:
        return None

    data = doc.to_dict()
    # Convert Firestore timestamps to ISO strings for JSON serialisation
    messages = []
    for msg in data.get("messages", []):
        messages.append({
            "role": msg["role"],
            "content": msg["content"],
            "sources": msg.get("sources", []),
            "timestamp": msg["timestamp"].isoformat() if hasattr(msg.get("timestamp"), "isoformat") else None,
        })

    return {
        "session_id": session_id,
        "title": data.get("title", "Untitled"),
        "createdAt": data.get("createdAt").isoformat() if data.get("createdAt") else None,
        "updatedAt": data.get("updatedAt").isoformat() if data.get("updatedAt") else None,
        "messages": messages,
    }
