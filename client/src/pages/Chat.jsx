import { useState, useRef, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';
import './Chat.css';

const API_URL = 'http://localhost:5000';

function Chat({ token, user, onLogout }) {
    const [sessions, setSessions] = useState([]);
    const [currentSessionId, setCurrentSessionId] = useState(null);
    const [messages, setMessages] = useState([]);
    const [input, setInput] = useState('');
    const [loading, setLoading] = useState(false);
    const [sessionsLoading, setSessionsLoading] = useState(true);
    const messagesEndRef = useRef(null);

    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    };

    useEffect(() => {
        scrollToBottom();
    }, [messages]);

    // Fetch sessions on mount
    useEffect(() => {
        fetchSessions();
    }, []);

    const fetchSessions = async () => {
        try {
            const response = await fetch(`${API_URL}/api/sessions`, {
                headers: {
                    Authorization: `Bearer ${token}`,
                },
            });

            if (!response.ok) {
                throw new Error('Failed to fetch sessions');
            }

            const data = await response.json();
            setSessions(data.sessions);

            // If there are sessions, select the most recent one
            if (data.sessions.length > 0) {
                selectSession(data.sessions[0].id);
            }
        } catch (err) {
            console.error('Error fetching sessions:', err);
        } finally {
            setSessionsLoading(false);
        }
    };

    const selectSession = async (sessionId) => {
        setCurrentSessionId(sessionId);
        setMessages([]);
        setLoading(true);

        try {
            const response = await fetch(`${API_URL}/api/sessions/${sessionId}/messages`, {
                headers: {
                    Authorization: `Bearer ${token}`,
                },
            });

            if (!response.ok) {
                throw new Error('Failed to fetch messages');
            }

            const data = await response.json();

            // Convert messages to the format used by the UI
            const formattedMessages = data.messages.map((msg) => ({
                type: msg.role === 'user' ? 'user' : 'assistant',
                content: msg.content,
                sources: msg.sources || [],
            }));

            // Add welcome message if no messages
            if (formattedMessages.length === 0) {
                setMessages([
                    {
                        type: 'assistant',
                        content:
                            "Hello! I'm the UoN Campus Guide AI. Ask me anything about the University of Nairobi - policies, services, locations, or campus life.",
                    },
                ]);
            } else {
                setMessages(formattedMessages);
            }
        } catch (err) {
            console.error('Error fetching messages:', err);
            setMessages([
                {
                    type: 'error',
                    content: `Error loading messages: ${err.message}`,
                },
            ]);
        } finally {
            setLoading(false);
        }
    };

    const createNewSession = async () => {
        try {
            const response = await fetch(`${API_URL}/api/sessions`, {
                method: 'POST',
                headers: {
                    Authorization: `Bearer ${token}`,
                },
            });

            if (!response.ok) {
                throw new Error('Failed to create session');
            }

            const newSession = await response.json();

            // Add to sessions list at the top
            setSessions((prev) => [newSession, ...prev]);

            // Select the new session
            setCurrentSessionId(newSession.id);
            setMessages([
                {
                    type: 'assistant',
                    content:
                        "Hello! I'm the UoN Campus Guide AI. Ask me anything about the University of Nairobi - policies, services, locations, or campus life.",
                },
            ]);
        } catch (err) {
            console.error('Error creating session:', err);
        }
    };

    const deleteSession = async (sessionId, e) => {
        e.stopPropagation(); // Prevent selecting the session

        try {
            const response = await fetch(`${API_URL}/api/sessions/${sessionId}`, {
                method: 'DELETE',
                headers: {
                    Authorization: `Bearer ${token}`,
                },
            });

            if (!response.ok) {
                throw new Error('Failed to delete session');
            }

            // Remove from sessions list
            setSessions((prev) => prev.filter((s) => s.id !== sessionId));

            // If the deleted session was selected, select another or create new
            if (currentSessionId === sessionId) {
                const remaining = sessions.filter((s) => s.id !== sessionId);
                if (remaining.length > 0) {
                    selectSession(remaining[0].id);
                } else {
                    setCurrentSessionId(null);
                    setMessages([]);
                }
            }
        } catch (err) {
            console.error('Error deleting session:', err);
        }
    };

    const handleSubmit = async (e) => {
        e.preventDefault();
        if (!input.trim() || loading) return;

        // Create a session if none exists
        let sessionId = currentSessionId;
        if (!sessionId) {
            try {
                const response = await fetch(`${API_URL}/api/sessions`, {
                    method: 'POST',
                    headers: {
                        Authorization: `Bearer ${token}`,
                    },
                });

                if (!response.ok) {
                    throw new Error('Failed to create session');
                }

                const newSession = await response.json();
                setSessions((prev) => [newSession, ...prev]);
                sessionId = newSession.id;
                setCurrentSessionId(sessionId);
            } catch (err) {
                setMessages((prev) => [
                    ...prev,
                    {
                        type: 'error',
                        content: `Error creating session: ${err.message}`,
                    },
                ]);
                return;
            }
        }

        const userMessage = input.trim();
        setInput('');
        setMessages((prev) => [...prev, { type: 'user', content: userMessage }]);
        setLoading(true);

        try {
            const response = await fetch(`${API_URL}/api/inference`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    Authorization: `Bearer ${token}`,
                },
                body: JSON.stringify({ query: userMessage, session_id: sessionId }),
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || data.msg || 'Request failed');
            }

            setMessages((prev) => [
                ...prev,
                {
                    type: 'assistant',
                    content: data.answer,
                    sources: data.sources,
                },
            ]);

            // Update session title in sidebar if it was "New Chat"
            setSessions((prev) =>
                prev.map((s) =>
                    s.id === sessionId && s.title === 'New Chat'
                        ? { ...s, title: userMessage.slice(0, 50) + (userMessage.length > 50 ? '...' : '') }
                        : s
                )
            );
        } catch (err) {
            setMessages((prev) => [
                ...prev,
                {
                    type: 'error',
                    content: `Error: ${err.message}`,
                },
            ]);
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="chat-container">
            <header className="chat-header">
                <div className="header-left">
                    <h1>UoN Campus Guide</h1>
                </div>
                <div className="header-right">
                    <span className="user-email">{user}</span>
                    <button onClick={onLogout} className="logout-button">
                        Logout
                    </button>
                </div>
            </header>

            <div className="chat-body">
                {/* Sidebar */}
                <aside className="chat-sidebar">
                    <button onClick={createNewSession} className="new-chat-button">
                        + New Chat
                    </button>

                    <div className="sessions-list">
                        {sessionsLoading ? (
                            <div className="sessions-loading">Loading...</div>
                        ) : sessions.length === 0 ? (
                            <div className="sessions-empty">No chats yet</div>
                        ) : (
                            sessions.map((session) => (
                                <div
                                    key={session.id}
                                    className={`session-item ${currentSessionId === session.id ? 'active' : ''}`}
                                    onClick={() => selectSession(session.id)}
                                >
                                    <span className="session-title">{session.title}</span>
                                    <button
                                        className="session-delete"
                                        onClick={(e) => deleteSession(session.id, e)}
                                        title="Delete chat"
                                    >
                                        x
                                    </button>
                                </div>
                            ))
                        )}
                    </div>
                </aside>

                {/* Main chat area */}
                <main className="chat-main">
                    <div className="messages-container">
                        {messages.map((message, index) => (
                            <div key={index} className={`message ${message.type}`}>
                                <div className="message-content">
                                    {message.type === 'assistant' ? (
                                        <ReactMarkdown
                                            components={{
                                                a: ({ href, children }) => (
                                                    <a href={href} target="_blank" rel="noopener noreferrer">
                                                        {children}
                                                    </a>
                                                ),
                                            }}
                                        >
                                            {message.content}
                                        </ReactMarkdown>
                                    ) : (
                                        message.content
                                    )}
                                    {message.sources && message.sources.length > 0 && (
                                        <div className="message-sources">
                                            <span className="sources-label">Sources:</span>
                                            {message.sources.map((src, i) => (
                                                <span key={i} className="source-tag">
                                                    {src.source}
                                                </span>
                                            ))}
                                        </div>
                                    )}
                                </div>
                            </div>
                        ))}
                        {loading && (
                            <div className="message assistant">
                                <div className="message-content loading">
                                    <span className="typing-indicator">
                                        <span></span>
                                        <span></span>
                                        <span></span>
                                    </span>
                                </div>
                            </div>
                        )}
                        <div ref={messagesEndRef} />
                    </div>
                </main>
            </div>

            <footer className="chat-footer">
                <form onSubmit={handleSubmit} className="chat-form">
                    <input
                        type="text"
                        value={input}
                        onChange={(e) => setInput(e.target.value)}
                        placeholder="Ask about UoN policies, services, or locations..."
                        disabled={loading}
                    />
                    <button type="submit" disabled={loading || !input.trim()}>
                        Send
                    </button>
                </form>
            </footer>
        </div>
    );
}

export default Chat;
