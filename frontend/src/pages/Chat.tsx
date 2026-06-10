import React, { useState, useRef, useEffect } from 'react';
import config from '../config/api';

interface Message {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
}

const Chat: React.FC = () => {
  const [messages, setMessages] = useState<Message[]>([
    {
      id: '0',
      role: 'assistant',
      content: 'Hello! I am WealthAdvisor. Ask me about stocks, portfolio risk, or financial documents.',
      timestamp: new Date().toISOString()
    }
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const sendMessage = async () => {
    if (!input.trim() || loading) return;

    const userMsg: Message = {
      id: Date.now().toString(),
      role: 'user',
      content: input,
      timestamp: new Date().toISOString()
    };

    setMessages(prev => [...prev, userMsg]);
    setInput('');
    setLoading(true);

    try {
      const res = await fetch(`${config.BASE_URL}${config.ENDPOINTS.chat}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_id: 'USR_001',
          message: input,
          thread_id: 'thread_1'
        })
      });
      const data = await res.json();

      const assistantMsg: Message = {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: data.response || 'Sorry, I could not process that request.',
        timestamp: new Date().toISOString()
      };
      setMessages(prev => [...prev, assistantMsg]);
    } catch (e) {
      setMessages(prev => [...prev, {
        id: (Date.now() + 1).toString(),
        role: 'assistant',
        content: 'Connection error. Make sure the API server is running on port 8000.',
        timestamp: new Date().toISOString()
      }]);
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  return (
    <div style={{
      display: 'flex', flexDirection: 'column', height: '100vh',
      background: '#0f0f1a', color: 'white'
    }}>
      <div style={{
        padding: '20px 30px', borderBottom: '1px solid #1a1a2e',
        background: '#1a1a2e'
      }}>
        <h2 style={{ fontSize: '20px', fontWeight: 'bold', color: '#4fc3f7' }}>
          WealthAdvisor
        </h2>
        <p style={{ color: '#888', fontSize: '12px' }}>
          AI-powered financial advisory agent
        </p>
      </div>

      <div style={{ flex: 1, overflowY: 'auto', padding: '20px 30px' }}>
        {messages.map((msg) => (
          <div key={msg.id} style={{
            display: 'flex',
            justifyContent: msg.role === 'user' ? 'flex-end' : 'flex-start',
            marginBottom: '16px'
          }}>
            <div style={{
              maxWidth: '70%',
              padding: '12px 16px',
              borderRadius: msg.role === 'user' ? '18px 18px 4px 18px' : '18px 18px 18px 4px',
              background: msg.role === 'user' ? '#1565c0' : '#1a1a2e',
              border: msg.role === 'assistant' ? '1px solid #333' : 'none',
              fontSize: '14px',
              lineHeight: '1.5'
            }}>
              {msg.role === 'assistant' && (
                <div style={{
                  fontSize: '11px', color: '#4fc3f7',
                  marginBottom: '6px', fontWeight: 'bold'
                }}>
                  WealthAdvisor
                </div>
              )}
              <div style={{ whiteSpace: 'pre-wrap' }}>{msg.content}</div>
              <div style={{
                fontSize: '10px', color: '#555',
                marginTop: '6px', textAlign: 'right'
              }}>
                {new Date(msg.timestamp).toLocaleTimeString()}
              </div>
            </div>
          </div>
        ))}

        {loading && (
          <div style={{ display: 'flex', justifyContent: 'flex-start', marginBottom: '16px' }}>
            <div style={{
              padding: '12px 16px', borderRadius: '18px 18px 18px 4px',
              background: '#1a1a2e', border: '1px solid #333'
            }}>
              <div style={{ display: 'flex', gap: '4px', alignItems: 'center' }}>
                {[0, 1, 2].map(i => (
                  <div key={i} style={{
                    width: '6px', height: '6px', borderRadius: '50%',
                    background: '#4fc3f7',
                    animation: `bounce 1s infinite ${i * 0.2}s`
                  }} />
                ))}
              </div>
            </div>
          </div>
        )}
        <div ref={bottomRef} />
      </div>

      <div style={{
        padding: '16px 30px', borderTop: '1px solid #1a1a2e',
        background: '#1a1a2e', display: 'flex', gap: '12px'
      }}>
        <input
          value={input}
          onChange={e => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Ask about stocks, portfolio risk, or financial documents..."
          style={{
            flex: 1, padding: '12px 16px', borderRadius: '10px',
            background: '#0f0f1a', border: '1px solid #333',
            color: 'white', fontSize: '14px', outline: 'none'
          }}
        />
        <button
          onClick={sendMessage}
          disabled={loading || !input.trim()}
          style={{
            padding: '12px 24px', borderRadius: '10px',
            background: loading || !input.trim() ? '#333' : '#1565c0',
            color: 'white', border: 'none', cursor: 'pointer',
            fontSize: '14px', fontWeight: 'bold'
          }}
        >
          Send
        </button>
      </div>
    </div>
  );
};

export default Chat;
