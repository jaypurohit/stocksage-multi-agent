import { useState } from "react";
import ChatView from "./components/ChatView";
import AnalyticsDashboard from "./components/AnalyticsDashboard";
import "./styles.css";

type Tab = "chat" | "analytics";

export default function App() {
  const [tab, setTab] = useState<Tab>("chat");
  return (
    <div className="app">
      <header className="app-header">
        <h1>StockSage</h1>
        <p>Collaborative multi-agent research — news RAG + quant compute, synthesized.</p>
      </header>

      <nav className="tabs">
        <button className={tab === "chat" ? "tab active" : "tab"} onClick={() => setTab("chat")}>Chat</button>
        <button className={tab === "analytics" ? "tab active" : "tab"} onClick={() => setTab("analytics")}>Analytics</button>
      </nav>

      {tab === "chat" ? <ChatView /> : <AnalyticsDashboard />}
    </div>
  );
}