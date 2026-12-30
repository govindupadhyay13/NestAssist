import React, { useEffect, useState } from "react";
import { Send, Loader2, AlertCircle, Plus } from "lucide-react";
import { api } from "../services/api.js";
import ChatMessage from "./ChatMessage.jsx";

const SUGGESTED_QUESTIONS = [
  "What is our current net worth?",
  "How is our wealth distributed?",
  "When does our term insurance expire?",
  "How much did we spend last month?",
  "Are there any important upcoming financial obligations?",
];

const CONV_STORAGE_KEY = "nestassist_conversation_id";

function createConversationId() {
  if (typeof crypto !== "undefined" && crypto.randomUUID) {
    return `conv-${crypto.randomUUID().slice(0, 8)}`;
  }
  return `conv-${Date.now()}`;
}

export default function ChatInterface() {
  const [conversationId, setConversationId] = useState(() => {
    const saved = sessionStorage.getItem(CONV_STORAGE_KEY);
    if (saved) return saved;
    const fresh = createConversationId();
    sessionStorage.setItem(CONV_STORAGE_KEY, fresh);
    return fresh;
  });
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .getChatHistory(conversationId)
      .then((turns) => {
        if (Array.isArray(turns) && turns.length > 0) {
          setMessages(
            turns.map((t, idx) => ({
              id: `${conversationId}-${idx}`,
              role: t.role,
              content: t.content,
            }))
          );
        }
      })
      .catch(() => {});
  }, [conversationId]);

  const handleNewConversation = () => {
    const fresh = createConversationId();
    sessionStorage.setItem(CONV_STORAGE_KEY, fresh);
    setConversationId(fresh);
    setMessages([]);
    setError("");
  };

  const handleSend = async (preset) => {
    const query = (preset ?? input).trim();
    if (!query || loading) return;

    setError("");
    if (!preset) setInput("");
    setMessages((prev) => [
      ...prev,
      { id: `u-${Date.now()}`, role: "user", content: query },
    ]);
    setLoading(true);

    try {
      const res = await api.sendChat(query, conversationId);
      setMessages((prev) => [
        ...prev,
        {
          id: `a-${Date.now()}`,
          role: "assistant",
          content: res.answer,
          confidence: res.confidence,
          sources: res.sources,
          limitations: res.limitations,
        },
      ]);
    } catch (err) {
      const detail = err.response?.data?.detail || err.message;
      setError(detail);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-2xs flex flex-col h-[calc(100vh-12rem)] min-h-[520px]">
      <div className="flex flex-wrap items-center justify-between gap-2 pb-4 border-b border-slate-200">
        <div className="flex flex-wrap gap-2">
          {SUGGESTED_QUESTIONS.map((q) => (
            <button
              key={q}
              type="button"
              onClick={() => handleSend(q)}
              disabled={loading}
              className="text-xs px-3 py-1.5 rounded-full bg-slate-50 hover:bg-emerald-50 text-slate-700 hover:text-emerald-800 border border-slate-200 hover:border-emerald-200 transition-colors"
            >
              {q}
            </button>
          ))}
        </div>
        <button
          type="button"
          onClick={handleNewConversation}
          disabled={loading}
          className="inline-flex items-center gap-1 text-xs px-2.5 py-1.5 rounded-lg bg-slate-50 hover:bg-slate-100 text-slate-700 border border-slate-200"
          title={`Session: ${conversationId}`}
        >
          <Plus className="w-3.5 h-3.5" />
          <span>New Chat</span>
        </button>
      </div>

      <div className="flex-1 overflow-y-auto py-4 space-y-4">
        {messages.length === 0 && (
          <div className="text-sm text-slate-500 text-center py-12">
            Ask a question about the Sharma family&apos;s net worth, investments, expenses, or
            uploaded PDF documents.
          </div>
        )}
        {messages.map((msg) => (
          <ChatMessage key={msg.id} message={msg} />
        ))}
        {loading && (
          <div className="flex items-center gap-2 text-xs text-slate-500">
            <Loader2 className="w-4 h-4 animate-spin text-emerald-700" />
            <span>Retrieving documents, running financial analytics, and querying Gemini...</span>
          </div>
        )}
      </div>

      {error && (
        <div className="mb-3 flex items-start gap-2 bg-rose-50 border border-rose-200 text-rose-800 rounded-lg p-3 text-xs">
          <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
          <span>{error}</span>
        </div>
      )}

      <form
        onSubmit={(e) => {
          e.preventDefault();
          handleSend();
        }}
        className="flex gap-2 pt-3 border-t border-slate-200"
      >
        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask NestAssist about your family's finances..."
          className="flex-1 px-3.5 py-2.5 text-sm bg-slate-50 border border-slate-200 rounded-lg focus:outline-none focus:border-emerald-600"
        />
        <button
          type="submit"
          disabled={loading || !input.trim()}
          className="inline-flex items-center gap-2 px-4 py-2.5 bg-emerald-700 hover:bg-emerald-800 disabled:opacity-50 text-white text-sm font-medium rounded-lg transition-colors"
        >
          <Send className="w-4 h-4" />
          <span>Send</span>
        </button>
      </form>
    </div>
  );
}
