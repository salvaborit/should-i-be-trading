import React from "react";
import type { DashboardData } from "../types/dashboard";
import TickerBar from "./TickerBar";
import AlertBanner from "./AlertBanner";
import HeroPanel from "./HeroPanel";
import CategoryPanel from "./CategoryPanel";
import SectorHeatmap from "./SectorHeatmap";
import ScoreBreakdown from "./ScoreBreakdown";

interface LayoutProps {
  data: DashboardData;
  mode: "swing" | "day";
  onModeChange: (mode: "swing" | "day") => void;
  onRefresh: () => void;
  lastUpdated: Date | null;
  isRefreshing: boolean;
}

const layoutStyles: Record<string, React.CSSProperties> = {
  container: {
    maxWidth: 1400,
    margin: "0 auto",
    padding: "0 8px 32px 8px",
  },
  grid: {
    display: "grid",
    gridTemplateColumns: "1fr 1fr",
    gap: 12,
  },
  fullWidth: {
    gridColumn: "1 / -1",
  },
};

export default function Layout({
  data,
  mode,
  onModeChange,
  onRefresh,
  lastUpdated,
  isRefreshing,
}: LayoutProps) {
  const categoryOrder: [string, string][] = [
    ["volatility", "momentum"],
    ["trend", "breadth"],
    ["macro", "execution"],
  ];

  return (
    <div style={layoutStyles.container}>
      <TickerBar
        tickers={data.ticker_tape}
        lastUpdated={lastUpdated}
        onRefresh={onRefresh}
        isRefreshing={isRefreshing}
      />

      <AlertBanner alert={data.alert} />

      <HeroPanel
        decision={data.decision}
        marketQualityScore={data.market_quality_score}
        executionWindowScore={data.execution_window_score}
        summary={data.summary}
        marketOpen={data.market_open}
        mode={mode}
        onModeChange={onModeChange}
      />

      <div className="layout-grid-responsive" style={layoutStyles.grid}>
        {categoryOrder.map(([left, right]) => (
          <React.Fragment key={`${left}-${right}`}>
            {left === "macro" && data.categories[left] ? (
              <CategoryPanel category={data.categories[left]} />
            ) : data.categories[left] ? (
              <CategoryPanel category={data.categories[left]} />
            ) : null}

            {right === "execution" ? (
              <div className="panel">
                <div
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    marginBottom: 12,
                  }}
                >
                  <span
                    style={{
                      textTransform: "uppercase",
                      fontSize: "var(--font-size-sm)",
                      color: "var(--text-secondary)",
                      letterSpacing: "0.1em",
                    }}
                  >
                    Execution Window
                  </span>
                  <span
                    style={{
                      fontSize: "var(--font-size-lg)",
                      fontWeight: 700,
                      color: scoreColor(data.execution_window.score),
                    }}
                  >
                    {data.execution_window.score}/100
                  </span>
                </div>
                <div
                  style={{
                    height: 4,
                    background: "var(--bg-secondary)",
                    borderRadius: 2,
                    marginBottom: 16,
                    overflow: "hidden",
                  }}
                >
                  <div
                    style={{
                      width: `${data.execution_window.score}%`,
                      height: "100%",
                      background: scoreColor(data.execution_window.score),
                      borderRadius: 2,
                    }}
                  />
                </div>
                {Object.values(data.execution_window.components).map((comp) => (
                  <div
                    key={comp.label}
                    style={{
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      padding: "6px 0",
                      borderBottom: "1px solid var(--border)",
                      fontSize: "var(--font-size-sm)",
                    }}
                  >
                    <span style={{ color: "var(--text-secondary)" }}>
                      {comp.label}
                    </span>
                    <span
                      style={{
                        fontWeight: 500,
                        color: scoreColor(comp.value),
                      }}
                    >
                      {comp.value}
                    </span>
                  </div>
                ))}
              </div>
            ) : data.categories[right] ? (
              <CategoryPanel category={data.categories[right]} />
            ) : null}
          </React.Fragment>
        ))}
      </div>

      <SectorHeatmap sectors={data.sector_heatmap} />

      <ScoreBreakdown categories={data.categories} />

      <style>{`
        @media (max-width: 768px) {
          .layout-grid-responsive {
            grid-template-columns: 1fr !important;
          }
        }
      `}</style>
    </div>
  );
}

function scoreColor(score: number): string {
  if (score >= 70) return "var(--green)";
  if (score >= 40) return "var(--amber)";
  return "var(--red)";
}
