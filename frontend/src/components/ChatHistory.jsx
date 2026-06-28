import { useEffect, useState } from "react";
import axios from "axios";
import { auth } from "../firebase";

async function authHeaders() {
  const token = await auth.currentUser.getIdToken();
  return { Authorization: `Bearer ${token}` };
}

export default function ChatHistory({ activeSessionId, onNewChat, onSelectSession }) {
  const [sessions, setSessions] = useState([]);

  useEffect(() => {
    let cancelled = false;
    authHeaders()
      .then((headers) => axios.get("/chats", { headers }))
      .then(({ data }) => {
        if (!cancelled) setSessions(data);
      })
      .catch(console.error);
    return () => { cancelled = true; };
  }, [activeSessionId]); // refresh when active session changes (new message added)

  const handleSelect = async (session) => {
    if (session.session_id === activeSessionId) return;
    try {
      const headers = await authHeaders();
      const { data } = await axios.get(`/chats/${session.session_id}`, { headers });
      onSelectSession(data.session_id, data.messages);
    } catch (err) {
      console.error("Failed to load session", err);
    }
  };

  const formatDate = (iso) => {
    if (!iso) return "";
    const d = new Date(iso);
    return d.toLocaleDateString(undefined, { month: "short", day: "numeric" });
  };

  return (
    <div className="sidebar">
      <div className="sidebar-header">
        <button className="new-chat-btn" onClick={onNewChat}>
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5">
            <path strokeLinecap="round" strokeLinejoin="round" d="M12 4.5v15m7.5-7.5h-15" />
          </svg>
          New Chat
        </button>
      </div>

      <div className="sidebar-sessions">
        {sessions.length === 0 ? (
          <p className="sidebar-empty">No conversations yet.</p>
        ) : (
          sessions.map((s) => (
            <div
              key={s.session_id}
              className={`session-item ${s.session_id === activeSessionId ? "active" : ""}`}
              onClick={() => handleSelect(s)}
            >
              <div className="session-title">{s.title}</div>
              <div className="session-date">{formatDate(s.updatedAt)}</div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
