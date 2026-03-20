import type { SectorEntry } from "../types/dashboard";

interface SectorHeatmapProps {
  sectors: SectorEntry[];
}

function heatmapBackground(changePct: number): string {
  // Clamp to -5..+5 for color intensity
  const clamped = Math.max(-5, Math.min(5, changePct));
  const intensity = Math.abs(clamped) / 5;

  if (clamped >= 0) {
    // Black to green
    const r = Math.round(0 * intensity);
    const g = Math.round(80 * intensity);
    const b = Math.round(20 * intensity);
    return `rgb(${r}, ${g}, ${b})`;
  } else {
    // Black to red
    const r = Math.round(80 * intensity);
    const g = Math.round(0 * intensity);
    const b = Math.round(10 * intensity);
    return `rgb(${r}, ${g}, ${b})`;
  }
}

function changeColor(changePct: number): string {
  return changePct >= 0 ? "var(--green)" : "var(--red)";
}

export default function SectorHeatmap({ sectors }: SectorHeatmapProps) {
  return (
    <div style={{ marginTop: 12 }}>
      <div
        style={{
          fontSize: "var(--font-size-sm)",
          color: "var(--text-muted)",
          textTransform: "uppercase",
          letterSpacing: "0.1em",
          marginBottom: 8,
          padding: "0 4px",
        }}
      >
        Sector Heatmap
      </div>
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(4, 1fr)",
          gap: 6,
        }}
      >
        {sectors.map((sector) => (
          <div
            key={sector.symbol}
            style={{
              background: heatmapBackground(sector.change_pct),
              border: "1px solid var(--border)",
              borderRadius: "var(--panel-radius)",
              padding: "10px 8px 8px 8px",
              textAlign: "center",
              minHeight: 80,
              display: "flex",
              flexDirection: "column",
              justifyContent: "space-between",
            }}
          >
            <div>
              <div
                style={{
                  fontWeight: 700,
                  fontSize: "var(--font-size-sm)",
                  color: "var(--text-primary)",
                  marginBottom: 2,
                }}
              >
                {sector.symbol}
              </div>
              <div
                style={{
                  fontSize: "var(--font-size-sm)",
                  fontWeight: 500,
                  color: changeColor(sector.change_pct),
                  marginBottom: 2,
                }}
              >
                {sector.change_pct >= 0 ? "+" : ""}
                {sector.change_pct.toFixed(2)}%
              </div>
              <div
                style={{
                  fontSize: "var(--font-size-xs)",
                  color: "var(--text-secondary)",
                }}
              >
                RSI: {sector.rsi.toFixed(0)}
              </div>
            </div>
            <div
              style={{
                display: "flex",
                justifyContent: "center",
                gap: 4,
                marginTop: 6,
              }}
            >
              <MaDot filled={sector.above_20d} title="20d" />
              <MaDot filled={sector.above_50d} title="50d" />
              <MaDot filled={sector.above_200d} title="200d" />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

function MaDot({ filled, title }: { filled: boolean; title: string }) {
  return (
    <span
      title={`Above ${title} MA`}
      style={{
        width: 6,
        height: 6,
        borderRadius: "50%",
        background: filled ? "var(--green)" : "transparent",
        border: filled ? "none" : "1px solid var(--text-muted)",
        display: "inline-block",
      }}
    />
  );
}
