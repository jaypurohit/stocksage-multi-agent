import { useEffect, useState } from "react";
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
} from "recharts";
import { getAnalytics } from "../api";
import type { GoldRow } from "../types";

const TICKERS = ["AAPL","MSFT","GOOG","TSLA","AMZN","META","NVDA","TSM","HPE","MU"];

export default function AnalyticsDashboard() {
  const [ticker, setTicker] = useState("NVDA");
  const [rows, setRows] = useState<GoldRow[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let cancelled = false;
    async function load() {
      setLoading(true);
      setError("");
      try {
        const data = await getAnalytics(ticker);
        // API returns newest-first; charts read left→right (oldest→newest)
        const chrono = [...data.rows].reverse().map((r) => ({
          ...r,
          day: r.date.slice(0, 10),
          cumulative_pct: r.cumulative_return * 100,
          volatility_pct: r.volatility_30 * 100,
        }));
        if (!cancelled) setRows(chrono);
      } catch (err) {
        if (!cancelled) setError(err instanceof Error ? err.message : "Failed to load");
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    load();
    return () => { cancelled = true; };
  }, [ticker]);

  return (
    <div className="dashboard">
      <div className="dash-controls">
        <label>Ticker: </label>
        <select value={ticker} onChange={(e) => setTicker(e.target.value)}>
          {TICKERS.map((t) => <option key={t} value={t}>{t}</option>)}
        </select>
      </div>

      {error && <div className="error">⚠️ {error}</div>}
      {loading && <div className="muted">Loading…</div>}

      {!loading && rows.length > 0 && (
        <>
          <ChartCard title="Price & Moving Averages">
            <LineChart data={rows}>
              <CartesianGrid strokeDasharray="3 3" stroke="#eef2f5" />
              <XAxis dataKey="day" tick={{ fontSize: 11 }} minTickGap={40} />
              <YAxis tick={{ fontSize: 11 }} domain={["auto", "auto"]} />
              <Tooltip />
              <Legend />
              <Line type="monotone" dataKey="close" stroke="#0b3d5c" dot={false} name="Close" />
              <Line type="monotone" dataKey="ma_7" stroke="#2563eb" dot={false} name="MA-7" />
              <Line type="monotone" dataKey="ma_30" stroke="#059669" dot={false} name="MA-30" />
            </LineChart>
          </ChartCard>

          <ChartCard title="30-Day Volatility (%)">
            <LineChart data={rows}>
              <CartesianGrid strokeDasharray="3 3" stroke="#eef2f5" />
              <XAxis dataKey="day" tick={{ fontSize: 11 }} minTickGap={40} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Line type="monotone" dataKey="volatility_pct" stroke="#d99a2b" dot={false} name="Volatility %" />
            </LineChart>
          </ChartCard>

          <ChartCard title="Cumulative Return (%)">
            <LineChart data={rows}>
              <CartesianGrid strokeDasharray="3 3" stroke="#eef2f5" />
              <XAxis dataKey="day" tick={{ fontSize: 11 }} minTickGap={40} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Line type="monotone" dataKey="cumulative_pct" stroke="#7c3aed" dot={false} name="Cumulative %" />
            </LineChart>
          </ChartCard>
        </>
      )}
    </div>
  );
}

function ChartCard({ title, children }: { title: string; children: React.ReactElement }) {
  return (
    <div className="chart-card">
      <h3>{title}</h3>
      <ResponsiveContainer width="100%" height={260}>
        {children}
      </ResponsiveContainer>
    </div>
  );
}