interface GaugeIndicatorProps {
  value: number;
  label: string;
  size?: number;
}

function gaugeColor(value: number): string {
  if (value >= 70) return "var(--green)";
  if (value >= 40) return "var(--amber)";
  return "var(--red)";
}

export default function GaugeIndicator({
  value,
  label,
  size = 120,
}: GaugeIndicatorProps) {
  const strokeWidth = size * 0.08;
  const radius = (size - strokeWidth) / 2;
  const cx = size / 2;
  const cy = size / 2 + radius * 0.1;

  // Semicircular arc from 180 degrees (left) to 0 degrees (right)
  const startAngle = Math.PI;
  const endAngle = 0;
  const totalAngle = Math.PI;
  const valueAngle = startAngle - (value / 100) * totalAngle;

  const arcX = (angle: number) => cx + radius * Math.cos(angle);
  const arcY = (angle: number) => cy - radius * Math.sin(angle);

  // Background arc (full semicircle)
  const bgPath = [
    `M ${arcX(startAngle)} ${arcY(startAngle)}`,
    `A ${radius} ${radius} 0 1 1 ${arcX(endAngle)} ${arcY(endAngle)}`,
  ].join(" ");

  // Value arc
  const largeArc = value > 50 ? 1 : 0;
  const valuePath = [
    `M ${arcX(startAngle)} ${arcY(startAngle)}`,
    `A ${radius} ${radius} 0 ${largeArc} 1 ${arcX(valueAngle)} ${arcY(valueAngle)}`,
  ].join(" ");

  const color = gaugeColor(value);

  return (
    <div style={{ textAlign: "center" }}>
      <svg width={size} height={size * 0.65} viewBox={`0 0 ${size} ${size * 0.65}`}>
        <path
          d={bgPath}
          fill="none"
          stroke="var(--border)"
          strokeWidth={strokeWidth}
          strokeLinecap="round"
        />
        {value > 0 && (
          <path
            d={valuePath}
            fill="none"
            stroke={color}
            strokeWidth={strokeWidth}
            strokeLinecap="round"
          />
        )}
        <text
          x={cx}
          y={cy - radius * 0.15}
          textAnchor="middle"
          dominantBaseline="middle"
          fill={color}
          fontSize={size * 0.22}
          fontWeight={700}
          fontFamily="var(--font-mono)"
        >
          {value}%
        </text>
      </svg>
      <div
        style={{
          fontSize: "var(--font-size-xs)",
          color: "var(--text-secondary)",
          marginTop: 2,
          textTransform: "uppercase",
          letterSpacing: "0.05em",
        }}
      >
        {label}
      </div>
    </div>
  );
}
