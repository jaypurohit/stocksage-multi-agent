import type { AskResponse, AnalyticsResponse } from "./types";

const API_BASE = import.meta.env.VITE_API_BASE ?? "http://localhost:8000";

export async function askQuestion(question: string, ticker?: string): Promise<AskResponse> {
  const res = await fetch(`${API_BASE}/ask`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, ticker: ticker || null }),
  });
  if (!res.ok) throw new Error(`Ask failed: ${res.status}`);
  return res.json();
}

export async function getAnalytics(ticker: string): Promise<AnalyticsResponse> {
  const res = await fetch(`${API_BASE}/analytics/${ticker}`);
  if (!res.ok) throw new Error(`Analytics failed: ${res.status}`);
  return res.json();
}