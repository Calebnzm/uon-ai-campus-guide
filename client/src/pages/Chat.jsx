import { useState, useRef, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';
import './Chat.css';

const API_URL = 'http://localhost:5000';

function Chat({ token, user, onLogout }) {
    const [messages, setMessages] = useState([
        {
            type: 'assistant',
            content: "Hello! I'm the UoN Campus Guide AI. Ask me anything about the University of Nairobi - policies, services, locations, or campus life.",
        },
    ]);
    const [input, setInput] = useState('');
    const [loading, setLoading] = useState(false);
    const messagesEndRef = useRef(null);

    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    };

    useEffect(() => {
        scrollToBottom();
    }, [messages]);

    const handleSubmit = async (e) => {
        e.preventDefault();
        if (!input.trim() || loading) return;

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
                body: JSON.stringify({ query: userMessage }),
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
                    <h1>🎓 UoN Campus Guide</h1>
                </div>
                <div className="header-right">
                    <span className="user-email">{user}</span>
                    <button onClick={onLogout} className="logout-button">
                        Logout
                    </button>
                </div>
            </header>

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
