import { useState, useRef, useEffect } from 'react';
import { HiOutlinePaperAirplane } from 'react-icons/hi2';
import ReactMarkdown from 'react-markdown';
import { chatAPI } from '../../api/client';
import toast from 'react-hot-toast';

function ChatMessage({ msg, onTimestampClick }) {
  const isUser = msg.role === 'user';

  return (
    <div className={`flex ${isUser ? 'justify-end' : 'justify-start'} animate-slide-up`}>
      <div className={`max-w-[80%] rounded-2xl px-4 py-3 ${
        isUser
          ? 'bg-primary-600/80 text-white rounded-br-md'
          : 'glass-card text-dark-100 rounded-bl-md'
      }`}>
        {isUser ? (
          <p className="text-sm">{msg.content}</p>
        ) : (
          <div className="text-sm prose prose-invert prose-sm max-w-none">
            <ReactMarkdown>{msg.content}</ReactMarkdown>
          </div>
        )}

        {/* Timestamp chips */}
        {msg.timestamps?.length > 0 && (
          <div className="flex flex-wrap gap-1.5 mt-3 pt-2 border-t border-dark-600/30">
            {msg.timestamps.map((ts, i) => (
              <button
                key={i}
                onClick={() => onTimestampClick(ts.start)}
                className="text-xs px-2 py-1 rounded-lg bg-primary-500/20 text-primary-300 hover:bg-primary-500/30 transition-colors flex items-center gap-1"
              >
                ▶ {Math.floor(ts.start / 60)}:{Math.floor(ts.start % 60).toString().padStart(2, '0')}
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

export default function ChatWindow({ documentId, onTimestampClick }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const messagesEndRef = useRef(null);

  useEffect(() => {
    if (documentId) {
      loadHistory();
    } else {
      setMessages([]);
    }
  }, [documentId]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const loadHistory = async () => {
    try {
      const { data } = await chatAPI.history(documentId);
      const history = data.flatMap((item) => [
        { role: 'user', content: item.question },
        { role: 'assistant', content: item.answer, timestamps: item.timestamps },
      ]);
      setMessages(history);
    } catch {
      // No history — that's fine
    }
  };

  const handleSend = async () => {
    if (!input.trim() || !documentId || loading) return;

    const question = input.trim();
    setInput('');
    setMessages((prev) => [...prev, { role: 'user', content: question }]);
    setLoading(true);

    // Add a loading placeholder
    setMessages((prev) => [...prev, { role: 'assistant', content: '', loading: true }]);

    try {
      const { data } = await chatAPI.ask(documentId, question);
      setMessages((prev) => {
        const updated = [...prev];
        updated[updated.length - 1] = {
          role: 'assistant',
          content: data.answer,
          timestamps: data.timestamps,
          loading: false,
        };
        return updated;
      });
    } catch (err) {
      setMessages((prev) => {
        const updated = [...prev];
        updated[updated.length - 1] = {
          role: 'assistant',
          content: 'Sorry, I encountered an error processing your question. Please try again.',
          loading: false,
        };
        return updated;
      });
      toast.error('Failed to get response');
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  if (!documentId) {
    return (
      <div className="flex-1 flex items-center justify-center text-dark-500">
        <div className="text-center">
          <p className="text-lg font-medium mb-1">No document selected</p>
          <p className="text-sm">Upload and select a document to start chatting</p>
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col h-full">
      {/* Messages area */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.length === 0 && (
          <div className="text-center text-dark-500 py-12">
            <p className="text-lg font-medium mb-1">Ask a question</p>
            <p className="text-sm">I'll answer based on the document content</p>
          </div>
        )}

        {messages.map((msg, i) => (
          <div key={i}>
            {msg.loading ? (
              <div className="flex justify-start">
                <div className="glass-card rounded-2xl rounded-bl-md px-4 py-3">
                  <div className="dot-pulse"><span></span><span></span><span></span></div>
                </div>
              </div>
            ) : (
              <ChatMessage msg={msg} onTimestampClick={onTimestampClick} />
            )}
          </div>
        ))}
        <div ref={messagesEndRef} />
      </div>

      {/* Input area */}
      <div className="p-4 border-t border-dark-700/50">
        <div className="flex gap-2">
          <input
            type="text"
            className="input-field flex-1"
            placeholder="Ask a question about this document..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            disabled={loading}
          />
          <button
            onClick={handleSend}
            disabled={!input.trim() || loading}
            className="btn-primary px-4 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            <HiOutlinePaperAirplane className="w-5 h-5" />
          </button>
        </div>
      </div>
    </div>
  );
}
