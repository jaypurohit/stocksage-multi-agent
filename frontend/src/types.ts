export interface Source {
  headline?: string;
  title?: string;
  source?: string;
  ticker?: string;
  pmid?: string;
  date?: string;
  year?: string | number;
  url?: string;
}

export interface AskResponse {
  answer: string;
  routed_to: string[];
  sources: Source[];
}

export interface GoldRow {
  date: string;
  close: number;
  daily_return: number;
  ma_7: number;
  ma_30: number;
  cumulative_return: number;
  volatility_30: number;
}

export interface AnalyticsResponse {
  ticker: string;
  rows: GoldRow[];
}