import type { CategoryData } from "../types/dashboard";

interface CategoryPanelProps {
  category: CategoryData;
}

const statusColorMap: Record<string, string> = {
  green: "var(--green)",
  amber: "var(--amber)",
  red: "var(--red)",
};

function scoreColor(score: number): string {
  if (score >= 70) return "var(--green)";
  if (score >= 40) return "var(--amber)";
  return "var(--red)";
}

export default function CategoryPanel({ category }: CategoryPanelProps) {
  const color = scoreColor(category.score);

  return (
    <div className="panel">
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          marginBottom: 8,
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
          {category.label}
        </span>
        <span
          style={{
            fontSize: "var(--font-size-lg)",
            fontWeight: 700,
            color,
          }}
        >
          {category.score}/100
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
            width: `${category.score}%`,
            height: "100%",
            background: color,
            borderRadius: 2,
            transition: "width 0.4s ease",
          }}
        />
      </div>

      {Object.entries(category.metrics).map(([key, metric]) => (
        <div
          key={key}
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            padding: "6px 0",
            borderBottom: "1px solid var(--border)",
            fontSize: "var(--font-size-sm)",
          }}
        >
          <span style={{ color: "var(--text-secondary)", flex: 1 }}>
            {metric.label}
          </span>
          <span
            style={{
              fontWeight: 500,
              color: "var(--text-primary)",
              marginRight: 10,
            }}
          >
            {metric.value}
          </span>
          <span
            style={{
              width: 8,
              height: 8,
              borderRadius: "50%",
              background: statusColorMap[metric.status] || "var(--text-muted)",
              flexShrink: 0,
            }}
          />
        </div>
      ))}
    </div>
  );
}
