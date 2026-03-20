import React from "react";
import type { TickerEntry } from "../types/dashboard";

interface TickerBarProps {
  tickers: TickerEntry[];
  lastUpdated: Date | null;
  onRefresh: () => void;
  isRefreshing: boolean;
}

const styles: Record<string, React.CSSProperties> = {
  wrapper: {
    background: "var(--bg-secondary)",
    borderBottom: "1px solid var(--border)",
    overflow: "hidden",
    position: "relative",
    marginBottom: 8,
  },
  header: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    padding: "4px 12px",
    fontSize: "var(--font-size-xs)",
    color: "var(--text-muted)",
    borderBottom: "1px solid var(--border)",
  },
  statusRow: {
    display: "flex",
    alignItems: "center",
    gap: 8,
  },
  liveDot: {
    width: 6,
    height: 6,
    borderRadius: "50%",
    background: "var(--green)",
    display: "inline-block",
    animation: "pulse-dot 2s ease-in-out infinite",
  },
  refreshBtn: {
    background: "none",
    border: "1px solid var(--border)",
    color: "var(--text-secondary)",
    cursor: "pointer",
    padding: "2px 8px",
    borderRadius: 3,
    fontFamily: "var(--font-mono)",
    fontSize: "var(--font-size-xs)",
  },
  track: {
    display: "flex",
    animation: "scroll-ticker 40s linear infinite",
    whiteSpace: "nowrap" as const,
    padding: "6px 0",
  },
  item: {
    display: "inline-flex",
    alignItems: "center",
    gap: 6,
    padding: "0 16px",
    fontSize: "var(--font-size-sm)",
    flexShrink: 0,
  },
  symbol: {
    fontWeight: 700,
    color: "var(--text-primary)",
  },
  price: {
    color: "var(--text-secondary)",
  },
};

export default function TickerBar({
  tickers,
  lastUpdated,
  onRefresh,
  isRefreshing,
}: TickerBarProps) {
  const formatTime = (d: Date | null) => {
    if (!d) return "--:--:--";
    return d.toLocaleTimeString();
  };

  const renderTickers = (tickers: TickerEntry[]) =>
    tickers.map((t, i) => (
      <span key={`${t.symbol}-${i}`} style={styles.item}>
        <span style={styles.symbol}>{t.symbol}</span>
        <span style={styles.price}>{t.price.toFixed(2)}</span>
        <span
          style={{
            color: t.change_pct >= 0 ? "var(--green)" : "var(--red)",
            fontWeight: 500,
          }}
        >
          {t.change_pct >= 0 ? "+" : ""}
          {t.change_pct.toFixed(2)}%
        </span>
      </span>
    ));

  return (
    <div style={styles.wrapper}>
      <div style={styles.header}>
        <div style={styles.statusRow}>
          <span style={styles.liveDot} />
          <span>LIVE</span>
          <span style={{ color: "var(--text-muted)" }}>
            {isRefreshing ? (
              <span style={{ color: "var(--amber)", fontStyle: "italic" }}>
                updating...
              </span>
            ) : (
              <>Last updated: {formatTime(lastUpdated)}</>
            )}
          </span>
        </div>
        <button style={styles.refreshBtn} onClick={onRefresh} title="Refresh">
          &#8635; Refresh
        </button>
      </div>
      <div style={{ overflow: "hidden" }}>
        <div style={styles.track}>
          {renderTickers(tickers)}
          {renderTickers(tickers)}
        </div>
      </div>
      <style>{`
        @keyframes scroll-ticker {
          from { transform: translateX(0); }
          to { transform: translateX(-50%); }
        }
        @keyframes pulse-dot {
          0%, 100% { opacity: 1; }
          50% { opacity: 0.3; }
        }
      `}</style>
    </div>
  );
}
