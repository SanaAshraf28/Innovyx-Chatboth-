import { useState } from "react";
import { signOut } from "firebase/auth";
import { auth } from "./firebase";
import { AuthProvider, useAuth } from "./AuthContext";
import LoginPage from "./pages/LoginPage";
import Chat from "./components/Chat";
import ChatHistory from "./components/ChatHistory";

function AppShell() {
  const user = useAuth();
  const [sessionId, setSessionId] = useState(null);
  const [messages, setMessages] = useState([]);
  const [historyKey, setHistoryKey] = useState(0); // increment to refresh sidebar

  if (user === undefined) {
    // Firebase still determining auth state
    return (
      <div className="loading-screen">
        <div className="spinner" />
      </div>
    );
  }

  if (!user) {
    return <LoginPage />;
  }

  const handleNewChat = () => {
    setSessionId(null);
    setMessages([]);
  };

  const handleSelectSession = (sid, sessionMessages) => {
    setSessionId(sid);
    setMessages(sessionMessages);
  };

  const handleSessionUpdate = (sid) => {
    setSessionId(sid);
    setHistoryKey((k) => k + 1);
  };

  return (
    <div className="app">
      <header className="app-header">
        <div>
          <h1>Teaching Assistant</h1>
          <p>Ask questions about the learning material</p>
        </div>
        <div className="header-right">
          <span className="user-email">{user.email}</span>
          <button className="signout-btn" onClick={() => signOut(auth)}>
            Sign Out
          </button>
        </div>
      </header>

      <div className="app-body">
        <ChatHistory
          key={historyKey}
          activeSessionId={sessionId}
          onNewChat={handleNewChat}
          onSelectSession={handleSelectSession}
        />
        <main className="app-main">
          <Chat
            sessionId={sessionId}
            initialMessages={messages}
            onSessionUpdate={handleSessionUpdate}
          />
        </main>
      </div>
    </div>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <AppShell />
    </AuthProvider>
  );
}
