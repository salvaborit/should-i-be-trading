import React from "react";
import type { CategoryData } from "../types/dashboard";

interface ScoreBreakdownProps {
  categories: Record<string, CategoryData>;
}

const statusColorMap: Record<string, string> = {
  green: "var(--green)",
  amber: "var(--amber)",
  red: "var(--red)",
};

function scoreStatus(score: number): string {
  if (score >= 70) return "green";
  if (score >= 40) return "amber";
  return "red";
}

const cellStyle: React.CSSProperties = {
  padding: "8px 12px",
  borderBottom: "1px solid var(--border)",
  fontSize: "var(--font-size-sm)",
};

const headerStyle: React.CSSProperties = {
  ...cellStyle,
  color: "var(--text-muted)",
  textTransform: "uppercase",
  fontSize: "var(--font-size-xs)",
  letterSpacing: "0.1em",
  fontWeight: 500,
};

export default function ScoreBreakdown({ categories }: ScoreBreakdownProps) {
  const entries = Object.entries(categories);
  let totalContribution = 0;

  const rows = entries.map(([, cat]) => {
    const contribution = (cat.weight * cat.score) / 100;
    totalContribution += contribution;
    const status = scoreStatus(cat.score);

    return {
      label: cat.label,
      weight: cat.weight,
      score: cat.score,
      contribution: contribution.toFixed(1),
      status,
    };
  });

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
        Score Breakdown
      </div>
      <div
        className="panel"
        style={{ padding: 0, overflow: "hidden" }}
      >
        <table
          style={{
            width: "100%",
            borderCollapse: "collapse",
            fontFamily: "var(--font-mono)",
          }}
        >
          <thead>
            <tr style={{ background: "var(--bg-secondary)" }}>
              <th style={{ ...headerStyle, textAlign: "left" }}>Category</th>
              <th style={{ ...headerStyle, textAlign: "right" }}>Weight</th>
              <th style={{ ...headerStyle, textAlign: "right" }}>Score</th>
              <th style={{ ...headerStyle, textAlign: "right" }}>
                Contribution
              </th>
              <th style={{ ...headerStyle, textAlign: "center" }}>Status</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.label}>
                <td style={{ ...cellStyle, color: "var(--text-primary)" }}>
                  {row.label}
                </td>
                <td
                  style={{
                    ...cellStyle,
                    textAlign: "right",
                    color: "var(--text-secondary)",
                  }}
                >
                  {row.weight}%
                </td>
                <td
                  style={{
                    ...cellStyle,
                    textAlign: "right",
                    fontWeight: 600,
                    color: statusColorMap[row.status],
                  }}
                >
                  {row.score}
                </td>
                <td
                  style={{
                    ...cellStyle,
                    textAlign: "right",
                    color: "var(--text-primary)",
                  }}
                >
                  {row.contribution}
                </td>
                <td style={{ ...cellStyle, textAlign: "center" }}>
                  <span
                    style={{
                      width: 8,
                      height: 8,
                      borderRadius: "50%",
                      background: statusColorMap[row.status],
                      display: "inline-block",
                    }}
                  />
                </td>
              </tr>
            ))}
            <tr style={{ background: "var(--bg-secondary)" }}>
              <td
                style={{
                  ...cellStyle,
                  fontWeight: 700,
                  color: "var(--text-primary)",
                  borderBottom: "none",
                }}
              >
                Total
              </td>
              <td style={{ ...cellStyle, borderBottom: "none" }} />
              <td style={{ ...cellStyle, borderBottom: "none" }} />
              <td
                style={{
                  ...cellStyle,
                  textAlign: "right",
                  fontWeight: 700,
                  color: "var(--text-primary)",
                  borderBottom: "none",
                }}
              >
                {totalContribution.toFixed(1)}
              </td>
              <td style={{ ...cellStyle, borderBottom: "none" }} />
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  );
}
