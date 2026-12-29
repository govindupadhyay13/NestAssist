import React from "react";
import ChatInterface from "../components/ChatInterface.jsx";

export default function Assistant() {
  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">AI Wealth Assistant</h1>
        <p className="text-sm text-slate-600 mt-0.5">
          Source-grounded answers powered by ChromaDB RAG, deterministic financial tools, and Gemini.
        </p>
      </div>
      <ChatInterface />
    </div>
  );
}
