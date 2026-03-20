export interface MetricData {
  value: number | string;
  label: string;
  status: "green" | "amber" | "red";
}

export interface CategoryData {
  score: number;
  weight: number;
  label: string;
  metrics: Record<string, MetricData>;
}

export interface ExecutionComponentData {
  value: number;
  label: string;
}

export interface ExecutionData {
  score: number;
  components: Record<string, ExecutionComponentData>;
}

export interface AlertData {
  type: "fomc" | "cpi" | "nfp";
  event: string;
  days_until: number;
}

export interface SectorEntry {
  symbol: string;
  name: string;
  change_pct: number;
  rsi: number;
  above_20d: boolean;
  above_50d: boolean;
  above_200d: boolean;
}

export interface TickerEntry {
  symbol: string;
  price: number;
  change_pct: number;
}

export interface DashboardData {
  timestamp: string;
  market_open: boolean;
  mode: string;
  decision: "YES" | "CAUTION" | "NO";
  market_quality_score: number;
  execution_window_score: number;
  summary: string;
  alert: AlertData | null;
  ticker_tape: TickerEntry[];
  categories: Record<string, CategoryData>;
  execution_window: ExecutionData;
  sector_heatmap: SectorEntry[];
}
