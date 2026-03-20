import GaugeIndicator from "./GaugeIndicator";
import ModeToggle from "./ModeToggle";

interface HeroPanelProps {
  decision: "YES" | "CAUTION" | "NO";
  marketQualityScore: number;
  executionWindowScore: number;
  summary: string;
  marketOpen: boolean;
  mode: "swing" | "day";
  onModeChange: (mode: "swing" | "day") => void;
}

const decisionColors: Record<string, string> = {
  YES: "var(--green)",
  CAUTION: "var(--amber)",
  NO: "var(--red)",
};

const decisionBgColors: Record<string, string> = {
  YES: "var(--green-dim)",
  CAUTION: "var(--amber-dim)",
  NO: "var(--red-dim)",
};

export default function HeroPanel({
  decision,
  marketQualityScore,
  executionWindowScore,
  summary,
  marketOpen,
  mode,
  onModeChange,
}: HeroPanelProps) {
  return (
    <div
      className="panel"
      style={{
        textAlign: "center",
        padding: "24px var(--panel-padding)",
        marginBottom: 12,
      }}
    >
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          marginBottom: 20,
        }}
      >
        <ModeToggle mode={mode} onModeChange={onModeChange} />
        {!marketOpen && (
          <span
            style={{
              fontSize: "var(--font-size-xs)",
              color: "var(--amber)",
              border: "1px solid var(--amber)",
              borderRadius: 3,
              padding: "2px 8px",
              textTransform: "uppercase",
              letterSpacing: "0.1em",
            }}
          >
            Market Closed
          </span>
        )}
      </div>

      <div
        style={{
          display: "inline-block",
          padding: "8px 32px",
          borderRadius: 6,
          background: decisionBgColors[decision],
          marginBottom: 20,
        }}
      >
        <span
          style={{
            fontSize: "var(--font-size-hero)",
            fontWeight: 700,
            color: decisionColors[decision],
            letterSpacing: "0.15em",
          }}
        >
          {decision}
        </span>
      </div>

      <div
        style={{
          display: "flex",
          justifyContent: "center",
          gap: 48,
          marginBottom: 20,
        }}
      >
        <GaugeIndicator
          value={marketQualityScore}
          label="Market Quality"
          size={130}
        />
        <GaugeIndicator
          value={executionWindowScore}
          label="Execution Window"
          size={130}
        />
      </div>

      <p
        style={{
          color: "var(--text-secondary)",
          fontSize: "var(--font-size-sm)",
          lineHeight: 1.6,
          maxWidth: 700,
          margin: "0 auto",
          textAlign: "left",
        }}
      >
        {summary}
      </p>
    </div>
  );
}
