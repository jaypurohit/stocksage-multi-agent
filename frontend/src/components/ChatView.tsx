import { useState } from "react";
import ReactMarkdown from "react-markdown";
import { askQuestion } from "../api";
import type { AskResponse } from "../types";
import RoutingBadges from "./RoutingBadges";
import Sources from "./Sources";

export default function ChatView() {
  const [question, setQuestion] = useState("");
  const [ticker, setTicker] = useState("");
  const [result, setResult] = useState<AskResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!question.trim()) return;
    setLoading(true);
    setError("");
    setResult(null);
    try {
      const data = await askQuestion(question, ticker.trim().toUpperCase());
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Request failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="chat">
      <form onSubmit={handleSubmit} className="chat-form">
        <textarea
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ask about a stock or a medical topic…"
          rows={3}
        />
        <div className="chat-row">
          <input
            value={ticker}
            onChange={(e) => setTicker(e.target.value)}
            placeholder="Ticker (optional, e.g. NVDA)"
          />
          <button type="submit" disabled={loading}>
            {loading ? "Thinking…" : "Ask"}
          </button>
        </div>
      </form>

      {error && <div className="error">⚠️ {error}</div>}

      {result && (
        <div className="answer-card">
          <RoutingBadges routedTo={result.routed_to} />
          <div className="answer-body">
            <ReactMarkdown>{result.answer}</ReactMarkdown>
          </div>
          <Sources sources={result.sources} />
        </div>
      )}
    </div>
  );
}